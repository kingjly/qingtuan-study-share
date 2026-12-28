"""Optional, separate HTTPS listener on the active home interface only.

The signing key exists only while issuing a single IP-specific server certificate.
Only the public trust certificate can be exported from the local parent session.
"""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import json
from pathlib import Path
import secrets
import ssl
import sys
from tempfile import TemporaryDirectory

from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from .storage import insist, setting, set_value


def _now():
    return datetime.now(timezone.utc)


def _issue(address):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    now = _now()
    ca = ec.generate_private_key(ec.SECP256R1())
    site = ec.generate_private_key(ec.SECP256R1())
    title = 'Qingtuan Home ' + secrets.token_hex(4).upper()
    issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, title)])
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, address)])

    def certificate(name, key, root):
        basic = x509.BasicConstraints(ca=root, path_length=0 if root else None)
        usage = x509.KeyUsage(digital_signature=not root, content_commitment=False,
                              key_encipherment=False, data_encipherment=False, key_agreement=False,
                              key_cert_sign=root, crl_sign=root, encipher_only=None, decipher_only=None)
        return (x509.CertificateBuilder().subject_name(name).issuer_name(issuer)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(minutes=10))
                .not_valid_after(now + timedelta(days=365 if root else 364))
                .add_extension(basic, critical=True).add_extension(usage, critical=True)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()), critical=False))

    anchor = certificate(issuer, ca, True).sign(ca, hashes.SHA256())
    leaf = (certificate(subject, site, False)
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.IPv4Address(address))]), critical=False)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(ca, hashes.SHA256()))
    # Keep only the leaf's encrypted PKCS#8 key. The CA has no renewal key.
    password = secrets.token_urlsafe(32)
    private = site.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                 serialization.BestAvailableEncryption(password.encode('ascii')))
    public = anchor.public_bytes(serialization.Encoding.DER)
    return dict(title=title, address=address, expires=leaf.not_valid_after_utc.timestamp(),
                root=base64.b64encode(public).decode('ascii'),
                fingerprint=hashlib.sha256(public).hexdigest().upper(),
                leaf=leaf.public_bytes(serialization.Encoding.PEM).decode('ascii'),
                password=password, key=private.decode('ascii'))


def _context(material):
    # Python's ssl accepts certificate paths. Delete even the encrypted files
    # before starting the listener, and never write a passphrase to these paths.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    with TemporaryDirectory(prefix='qt-site-') as temp:
        pem = Path(temp) / 'site.pem'
        pem.write_bytes((material['leaf'] + material['key']).encode('ascii'))
        ctx.load_cert_chain(str(pem), password=material['password'])
    return ctx


class VoiceOptions(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    enabled: bool
    address: str = Field(default='', max_length=15)
    port: int = Field(default=0, ge=0, le=65535)
    remember: bool = False
    renew: bool = False


class VoiceEntrance:
    """All lifecycle changes use the same lock as the HTTP home listener."""
    def __init__(self, net):
        self.net = net
        self.listener = None
        self.port = net.port + 1 if net.port < 65535 else net.port - 1
        self.certificate = None
        self.profile = ''
        self.error = ''
        self.auto = False

    def _configure(self, interface, port, remember, *, restore=False, renew=False):
        from .network import bind, Listener
        from .router import protect, unlock
        insist(1024 <= port <= 65535 and port != self.net.port, '请选择不同于原地址的端口，范围 1024 到 65535。')
        insist(not remember or (self.net.remembered and sys.platform == 'win32'), '请先在 Windows 主机记住家庭网络。')
        with self.net.store.connect(True) as c:
            raw = setting(c, 'voice.cert')
            stored_profile = setting(c, 'voice.interface')
        try:
            cert = self.certificate if self.profile == interface.key else None
            if not renew and not cert and stored_profile == interface.key and raw:
                cert = json.loads(unlock(raw))
            if not cert or renew:
                # Never silently replace a certificate on automatic startup.
                insist(not restore, '请在主机重新开启语音入口并核对证书。', 409)
                cert = _issue(interface.address)
            insist(cert['address'] == interface.address and cert['expires'] > _now().timestamp(),
                   '语音证书已到期或地址已变。请勾选更换证书，在设备上移除旧证书。', 409)
            tls = _context(cert)
            protected = protect(json.dumps(cert)) if sys.platform == 'win32' else ''
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(409, '无法读取或生成语音证书。请核对系统时间和 Windows 账户，必要时更换证书。') from None

        try:
            sock = bind(interface.address, port)
        except OSError:
            raise HTTPException(409, '语音端口不可用，请换一个端口。原家庭入口仍然可用。') from None
        try:
            listener = Listener(self.net.app, sock, tls=tls)
            listener.start()
        except Exception:
            sock.close()
            raise HTTPException(409, '语音入口启动失败。原家庭入口仍然可用。') from None
        try:
            with self.net.store.connect(True, True) as c:
                set_value(c, 'voice.interface', interface.key)
                set_value(c, 'voice.cert', protected)
                set_value(c, 'voice.port', str(port))
                set_value(c, 'voice.auto', interface.key if remember else '')
        except Exception:
            listener.close()
            raise HTTPException(409, '无法保存语音配置，请检查学堂的数据目录。') from None
        self.port, self.auto = port, remember
        self.certificate, self.profile = cert, interface.key
        self.listener = listener
        self.error = ''

    def restore(self):
        if sys.platform != 'win32':
            return
        with self.net.store.connect(True) as c:
            desired = setting(c, 'voice.auto')
            port = setting(c, 'voice.port', '')
        if desired and desired == self.net.current.key:
            self.auto = True
            try:
                self._configure(self.net.current, int(port), True, restore=True)
            except HTTPException as exc:
                self.error = exc.detail
            except Exception:
                self.error = '语音入口已暂停，请确认地址和端口后重新开启。'

    def forget_auto(self):
        with self.net.store.connect(True, True) as c:
            set_value(c, 'voice.auto', '')
        self.auto = False
        self.error = ''

    def close(self):
        listener, self.listener = self.listener, None
        if listener:
            listener.close()
            with self.net.store.connect(True, True) as c:
                c.execute("DELETE FROM sessions WHERE device IN (SELECT id FROM devices WHERE token LIKE 'tls:%')")
                c.execute("UPDATE devices SET state='expired' WHERE token LIKE 'tls:%' AND state='pending'")

    def check(self):
        if self.listener and (not self.listener.thread.is_alive()
                              or self.certificate['expires'] <= _now().timestamp()):
            self.close()
            self.error = '语音入口中断或证书过期，请重新开启并核对证书。'

    def change(self, options):
        with self.net.changed:
            available = self.net._scan()
            if not options.enabled:
                self.close()
                self.forget_auto()
            else:
                active = self.net.current
                insist(active and active.private and not self.net.quit.is_set() and active.address == options.address,
                       '请先开启家庭访问并刷新当前地址。', 409)
                insist(not self.listener, '语音入口已经开启，请刷新页面。', 409)
                self._configure(active, options.port or self.port, options.remember, renew=options.renew)
            return self.net._status(available)

    def status(self):
        from .network import qr_rows
        result = dict(enabled=bool(self.listener), port=self.port, error=self.error, remember=self.auto,
                      canRemember=sys.platform == 'win32' and self.net.remembered)
        if self.listener:
            cert = self.certificate
            url = f"https://{self.net.current.address}:{self.port}/"
            result.update(url=url, qr=qr_rows(url), fingerprint=cert['fingerprint'],
                          title=cert['title'], expires=cert['expires'])
        return result


def valid_endpoint(req, net, host):
    """Only a live TLS listener on the selected NIC can grant the HTTPS origin."""
    active = getattr(net, 'current', None)
    voice = getattr(net, 'voice', None)
    endpoint = req.scope.get('server')
    return bool(active and voice and voice.listener and endpoint
                and tuple(endpoint) == (active.address, voice.port)
                and host == f'{active.address}:{voice.port}')


def install(app, sessions, net):
    @app.post('/api/parent/network/voice')
    def change(req: Request, options: VoiceOptions):
        sessions.require(req, True, True)
        insist(hasattr(net, 'voice'), '请使用家庭启动程序。')
        return net.voice.change(options)

    @app.get('/api/parent/network/voice/certificate')
    def public_certificate(req: Request):
        sessions.require(req, True, True)
        insist(hasattr(net, 'voice'), '请使用家庭启动程序。')
        with net.changed:
            net._scan()
            insist(net.voice.listener, '请先开启语音入口。', 409)
            cert = net.voice.certificate
            return dict(der=cert['root'], fingerprint=cert['fingerprint'])
