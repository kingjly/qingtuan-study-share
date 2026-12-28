"""Use only a second loopback address and a fresh, process-local trust store."""
import base64
from dataclasses import replace
from datetime import timedelta
import hashlib
import ssl
import sys
from urllib.parse import urlsplit

import httpx
import pytest

from household import MOCK, household
from school import secure_voice
from school.network import bind
from school.storage import setting, set_value


HEADERS = {'x-qingtuan': 'home', 'x-qt-tab': 'test-local-parent'}
VOICE = 'api/parent/network/voice'


def setup(host):
    assert host.get('api/gate').json()['local']
    assert host.post(VOICE, json={'enabled': True}).status_code == 403
    assert host.get(VOICE + '/certificate').status_code == 403
    assert host.post('api/unlock', json={'action': 'setup', 'pin': 'example-only'}).is_success
    assert host.post(VOICE, json={'enabled': True, 'address': MOCK.address}).status_code == 409
    return host.post('api/parent/network', json={'address': MOCK.address, 'remember': True}).json()


def activate(host, remember=False, renew=False, address=MOCK.address):
    with bind(address, 0) as tmp:
        port = tmp.getsockname()[1]
    data = dict(enabled=True, address=address, port=port, remember=remember, renew=renew)
    result = host.post(VOICE, json=data)
    assert result.is_success, result.text
    return result.json()['voice']


def certificate(host, voice):
    data = host.get(VOICE + '/certificate').json()
    assert set(data) == {'der', 'fingerprint'}
    der = base64.b64decode(data['der'])
    assert hashlib.sha256(der).hexdigest().upper() == voice['fingerprint'] == data['fingerprint']
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cadata=der)
    return ctx


def authorize(host, child, tls):
    gate = child.get('api/gate')
    assert gate.json()['state'] == 'pending' and not gate.json()['local']
    cookie = gate.headers['set-cookie']
    assert ('__Host-' in cookie) == tls
    assert ('Secure' in cookie) == tls and 'HttpOnly' in cookie
    assert child.get('api/home').status_code == 401
    pending = next(d for d in host.get('api/parent/devices').json() if d['pin'] == gate.json()['pin'])
    assert bool(pending['secure']) == tls
    assert host.post('api/parent/devices', json=dict(id=pending['id'], allow=True)).is_success
    assert child.get('api/gate').json()['state'] == 'ok'
    return pending['id']


def test_paired_tls_is_separate_and_can_be_closed(tmp_path):
    with household(tmp_path) as (url, net, app), httpx.Client(base_url=url, headers=HEADERS, trust_env=False) as host:
        initial = setup(host)
        assert not initial['voice']['enabled'] and not net.voice.listener
        assert host.get(VOICE + '/certificate').status_code == 409
        for address, port, code in [(MOCK.address, net.port, 400), (MOCK.address, 443, 400),
                                    ('0.0.0.0', 17653, 409), (MOCK.address, 65536, 422)]:
            assert host.post(VOICE, json=dict(enabled=True, address=address, port=port)).status_code == code
        with bind(MOCK.address, 0) as occupied:
            command = dict(enabled=True, address=MOCK.address, port=occupied.getsockname()[1])
            assert host.post(VOICE, json=command).status_code == 409
            assert net.current == MOCK and not net.voice.listener
        voice = activate(host)
        assert voice['enabled'] and voice['url'] == f"https://{MOCK.address}:{voice['port']}/"
        assert voice['qr'] and all(set(row) <= {'1', '0'} for row in voice['qr'])
        assert not {'key', 'password', 'root', 'leaf'}.intersection(voice)
        backup = host.get('api/parent/backup').content
        assert backup.startswith(b'SQLite') and b'PRIVATE KEY' not in backup and voice['fingerprint'].encode() not in backup
        ctx = certificate(host, voice)
        with pytest.raises(httpx.ConnectError):
            httpx.get(voice['url']+'api/ping', verify=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT), trust_env=False)
        with httpx.Client(base_url=initial['url'], trust_env=False, headers=HEADERS) as http, \
             httpx.Client(base_url=voice['url'], verify=ctx, trust_env=False, headers=HEADERS) as https:
            assert 'microphone=()' in http.get('api/ping').headers['permissions-policy']
            authorize(host, http, False)
            https.cookies.update(http.cookies)
            secure_id = authorize(host, https, True)
            assert 'microphone=(self)' in https.get('api/ping').headers['permissions-policy']
            assert https.get('api/gate', headers={'host': urlsplit(initial['url']).netloc}).status_code == 403
            assert https.get('api/gate', headers={'origin': initial['url'].rstrip('/')}).status_code == 403
            assert https.get('api/gate', headers={'origin': voice['url'].rstrip('/')}).is_success
            login = https.post('api/unlock', json={'pin': 'example-only'})
            assert login.is_success and 'Secure' in login.headers['set-cookie']
            assert https.get('api/parent/overview').is_success
            assert not http.get('api/gate').json()['parent']
            assert https.get(VOICE + '/certificate').status_code == 403
            assert https.post(VOICE, json={'enabled': False}).status_code == 403
            assert host.post('api/parent/devices', json={'id': secure_id, 'allow': False}).is_success
            assert https.get('api/parent/overview').status_code == 401
            assert http.get('api/gate').json()['state'] == 'ok'
            status = host.post(VOICE, json={'enabled': False}).json()
            assert not net.voice.listener and not status['voice']['enabled']
            assert (initial['url'], initial['qr']) == (status['url'], status['qr'])
            assert http.get('api/gate').json()['state'] == 'ok'
            assert host.get(VOICE + '/certificate').status_code == 409
        assert activate(host)['fingerprint'] == voice['fingerprint']
        host.post(VOICE, json={'enabled': False}).raise_for_status()
        assert activate(host, renew=True)['fingerprint'] != voice['fingerprint']
        assert host.post('api/parent/network', json={'address': ''}).is_success
        assert not net.listener and not net.voice.listener


@pytest.mark.skipif(sys.platform != 'win32', reason='Windows account protection')
def test_restore_requires_same_home_and_a_valid_protected_key(tmp_path):
    with household(tmp_path) as (url, net, app), httpx.Client(base_url=url, headers=HEADERS, trust_env=False) as host:
        setup(host)
        voice = activate(host, remember=True)
        ctx = certificate(host, voice)
        with net.store.connect(True) as c:
            protected = setting(c, 'voice.cert')
            assert protected and 'PRIVATE KEY' not in protected and voice['fingerprint'] not in protected
    with household(tmp_path, [replace(MOCK, identity='different-network')]) as (_, net, _):
        assert not net.current and not net.voice.listener
    devices = [MOCK]
    with household(tmp_path, devices) as (_, net, _):
        info = net.status()['voice']
        assert info['url'] == voice['url'] and info['fingerprint'] == voice['fingerprint']
        assert httpx.get(info['url']+'api/ping', verify=ctx, trust_env=False).is_success
        devices.clear()
        assert not net.status()['voice']['enabled'] and not net.listener and not net.voice.listener
        devices.append(replace(MOCK,identity='other-private-network'))
        assert not net.status()['voice']['enabled'] and not net.listener
        devices[:]=[MOCK]
        resumed=net.status()['voice']
        assert resumed['url']==info['url'] and resumed['fingerprint']==voice['fingerprint']
        assert httpx.get(resumed['url']+'api/ping',verify=ctx,trust_env=False).is_success
        devices.clear()
        assert not net.status()['voice']['enabled'] and not net.listener
        with net.store.connect(True, True) as c:
            set_value(c, 'voice.cert', 'not-a-protected-key')
    with household(tmp_path) as (_, net, _):
        assert net.current and not net.voice.listener and net.status()['voice']['error']
        net.change('')
    with household(tmp_path) as (_, net, _):
        assert not net.current and not net.voice.listener


def test_expired_voice_cert_pauses_only_https_and_requires_renewal(tmp_path, monkeypatch):
    with household(tmp_path) as (url, net, app), httpx.Client(base_url=url, headers=HEADERS, trust_env=False) as host:
        initial = setup(host)
        first = activate(host)
        previous = certificate(host, first)
        with monkeypatch.context() as patch:
            later = secure_voice._now() + timedelta(days=366)
            patch.setattr(secure_voice, '_now', lambda: later)
            status = host.get('api/parent/network').json()
            assert not status['voice']['enabled'] and status['voice']['error']
            assert status['url'] == initial['url'] and status['qr'] == initial['qr']
            assert status['remember'] and net.current == MOCK
            assert httpx.get(status['url']+'api/ping', trust_env=False).is_success
            assert host.get(VOICE+'/certificate').status_code == 409
            attempt = host.post(VOICE, json=dict(enabled=True, address=MOCK.address, port=first['port']))
            assert attempt.status_code == 409 and not net.voice.listener
        renewed = activate(host, renew=True)
        assert first['fingerprint'] != renewed['fingerprint']
        with pytest.raises(httpx.ConnectError):
            httpx.get(renewed['url']+'api/ping', verify=previous, trust_env=False)
        assert httpx.get(renewed['url']+'api/ping', verify=certificate(host, renewed), trust_env=False).is_success


def test_ip_change_never_moves_listener_or_certificate_silently(tmp_path):
    interfaces = [MOCK]
    with household(tmp_path, interfaces) as (url, net, app), httpx.Client(base_url=url, headers=HEADERS, trust_env=False) as host:
        initial = setup(host)
        first = activate(host, remember=sys.platform == 'win32')
        new_ip = '127.0.0.4'
        interfaces[0] = replace(MOCK, address=new_ip)
        changed = host.get('api/parent/network').json()
        assert not changed['url'] and not changed['voice']['enabled']
        assert not net.listener and not net.voice.listener
        assert changed['localURL'] == initial['localURL']
        with net.store.connect(True) as c:
            assert setting(c, 'lan') == MOCK.key
        assert host.post(VOICE, json=dict(enabled=True, address=MOCK.address)).status_code == 409
        updated = host.post('api/parent/network', json=dict(address=new_ip, remember=True)).json()
        assert updated['port'] == initial['port'] and updated['address'] == new_ip
        assert not updated['voice']['enabled'] and not updated['voice']['remember']
        next_voice = activate(host, address=new_ip)
        assert next_voice['fingerprint'] != first['fingerprint']
        assert httpx.get(next_voice['url']+'api/ping', verify=certificate(host, next_voice), trust_env=False).is_success
        assert host.post(VOICE, json={'enabled': False}).json()['url'] == updated['url']
        with net.store.connect(True) as c:
            assert setting(c, 'lan') == interfaces[0].key
