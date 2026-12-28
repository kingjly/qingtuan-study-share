"""One loopback application and an optional listener on a chosen home interface."""
from __future__ import annotations
import asyncio
from dataclasses import dataclass
import hashlib
import ipaddress as ip
import socket
import sys
import threading
import time

import qrcode
import uvicorn

from .storage import insist, setting, set_value

PRIVATE = tuple(ip.ip_network(n) for n in ('192.168.0.0/16','172.16.0.0/12','10.0.0.0/8'))
DEFAULT_PORT = 17652
NETWORK_POLL_SECONDS = 5

@dataclass(frozen=True)
class Interface:
    address:str
    prefix:int
    label:str
    identity:str
    private:bool

    @property
    def network(self):
        return ip.ip_network(f"{self.address}/{self.prefix}",strict=False)

    @property
    def network_key(self):
        return 'v2:'+hashlib.sha256(self.identity.encode()).hexdigest()

    @property
    def key(self):
        endpoint=f"{self.address}/{self.prefix}"
        return self.network_key+':'+hashlib.sha256(endpoint.encode()).hexdigest()

    def public(self):
        return dict(address=self.address,prefix=self.prefix,label=self.label,private=self.private)

    def accepts(self,host,peer):
        if not (self.private and host==self.address):return False
        try:
            addr=ip.IPv4Address(peer)
            subnet=self.network
            return addr in subnet and addr not in (subnet.network_address,subnet.broadcast_address)
        except (ValueError,TypeError):
            return False

def interfaces(profiles,addresses):
    """Keep preferred RFC 1918 addresses whose *whole* subnet is private."""
    choices=[]
    profile={}
    for idx,net_id,category in profiles:
        if idx in profile:profile[idx]=None
        else:profile[idx]=(net_id,category)
    for idx,label,address,prefix,state in addresses:
        if not profile.get(idx) or state!=4 or not 1<=prefix<=30:continue
        ident,category=profile[idx]
        try:
            adapter=Interface(address,prefix,label,ident,category==1 and bool(ident))
            subnet=adapter.network
            if subnet.version!=4 or not any(subnet.subnet_of(home) for home in PRIVATE):continue
            if not adapter.accepts(address,address) and adapter.private:continue
            choices.append(adapter)
        except ValueError:continue
    return sorted([a for a in choices if sum(b.address==a.address for b in choices)==1],
                  key=lambda a:(not a.private,a.label,a.address))

def private_identities(connections):
    """A single private Windows network must own this adapter. Reject ambiguity."""
    result={}
    for adapter,network,category in connections:
        adapter=adapter.strip('{}').lower()
        network=network.strip('{}').lower()
        if adapter in result or not adapter or not network or category!=1:
            result[adapter]=''
        else:
            result[adapter]=adapter+'/'+network
    return {nic:key for nic,key in result.items() if key}

def _connected():
    import pythoncom
    from .windows_network import connected_profiles
    pythoncom.CoInitialize()
    try:return private_identities(connected_profiles())
    finally:pythoncom.CoUninitialize()

def query_windows():
    if sys.platform!='win32':return []
    import pythoncom
    from win32com.client import GetObject
    from .windows_network import connected_profiles
    pythoncom.CoInitialize()
    try:
        w=GetObject(r"winmgmts:\\.\root\StandardCimv2")
        profiles=[(int(p.InterfaceIndex),str(p.InstanceID or '').strip('{}').lower(),int(p.NetworkCategory))
                  for p in w.ExecQuery('SELECT InterfaceIndex,InstanceID,NetworkCategory FROM MSFT_NetConnectionProfile')]
        addresses=[(int(a.InterfaceIndex),str(a.InterfaceAlias),str(a.IPAddress),int(a.PrefixLength),int(a.AddressState))
                   for a in w.ExecQuery('SELECT InterfaceIndex,InterfaceAlias,IPAddress,PrefixLength,AddressState FROM MSFT_NetIPAddress WHERE AddressFamily=2')]
        active=private_identities(connected_profiles())
        return interfaces([(idx,active.get(nic,''),cat) for idx,nic,cat in profiles],addresses)
    finally:
        w=None
        pythoncom.CoUninitialize()

def qr_rows(url):
    qr=qrcode.QRCode(border=4,box_size=1,error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    return [''.join('1' if v else '0' for v in line) for line in qr.get_matrix()]

def bind(address,port):
    handle=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            handle.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        handle.bind((address,port))
        handle.setblocking(False)
        return handle
    except BaseException:
        handle.close()
        raise

class _HomeLoop(asyncio.SelectorEventLoop):
    async def create_server(self,*args,**kwargs):
        # A sleeping tablet can leave a TLS connection idle without echoing
        # close_notify. Bound that final handshake, not an in-flight answer.
        if kwargs.get("ssl") is not None:
            kwargs.setdefault("ssl_shutdown_timeout",1)
        return await super().create_server(*args,**kwargs)

class Listener:
    """Bind before starting Uvicorn, so a conflict never reaches sys.exit."""
    def __init__(self,app,handle,*,tls=None):
        self.sock=handle
        config=uvicorn.Config(app,log_level="error",log_config=None,
                      access_log=False,proxy_headers=False,server_header=False,lifespan='on' if handle.getsockname()[0]=='127.0.0.1' else 'off',
                      ws='none',http='h11',loop='asyncio',timeout_keep_alive=3,timeout_graceful_shutdown=5)
        if tls is not None:
            config.load()
            config.ssl=tls
        self.server=uvicorn.Server(config)
        self.thread=threading.Thread(target=self._run,name="QingtuanHTTPS" if tls else "QingtuanHTTP",daemon=True)
    def _run(self):
        with self.sock,asyncio.Runner(loop_factory=_HomeLoop) as loop:
            loop.run(self.server.serve(sockets=[self.sock]))
    def start(self):
        self.thread.start()
        for _ in range(200):
            if self.server.started and self.thread.is_alive():return
            if not self.thread.is_alive():break
            time.sleep(.02)
        self.close()
        raise OSError('服务未能启动。')
    def close(self):
        self.server.should_exit=True
        self.thread.join(7)

class Household:
    def __init__(self,port,*,discover=query_windows,preferred=DEFAULT_PORT):
        self.port=port
        self.preferred=preferred
        self.discover=discover
        self.local_url=f'http://127.0.0.1:{port}/'
        self.current=None
        self.listener=None
        self._desired=''
        self.changed=threading.RLock()
        self.error=''
        self.warning=''
        self.checked_at=0
        self.app=None
        self.quit=threading.Event()
        self.monitor=None
        from .secure_voice import VoiceEntrance
        self.voice=VoiceEntrance(self)

    @property
    def remembered(self):
        return bool(self._desired)

    def attach(self,app):
        self.app=app
        self.store=app.state.store
        with self.store.connect(True,True) as c:
            # A restart closes all parent sessions. A paired child's device can resume.
            c.execute('DELETE FROM sessions')
            self._desired=setting(c,'lan','') if setting(c,'secret') else ''
        if self.remembered:
            with self.changed:self._scan()
        self.monitor=threading.Thread(target=self._watch,name='HomeNetwork',daemon=True)
        self.monitor.start()

    def _resume(self,options):
        # Pre-1.5.1 keys can represent the same adapter on *any* Wi-Fi.
        # Never learn a replacement from the first network seen after an update.
        if not self._desired.startswith('v2:'):
            self.warning='旧设置缺少家庭网络标识。请回家后取消记住网络，再重新选择并记住。'
            return
        self.warning=''
        if self.port!=self.preferred:
            self.warning='原端口被占用，家庭访问已暂停。请释放原端口后重启学堂。'
            return
        matches=[a for a in options if a.private and a.key==self._desired]
        if len(matches)!=1:
            if any(a.private and self._desired.startswith(a.network_key+':') for a in options):
                self.warning='家庭网络的电脑地址有变化。恢复原地址后会自动连接，也可以取消记住网络后重新设置。'
            return
        try:
            self._open(matches[0])
        except OSError:
            self.warning='原家庭地址暂不可用，学堂会自动重试。'
            return
        self.voice.restore()

    def _scan(self,*,resume=True):
        started=time.monotonic()
        try:
            options=self.discover()
            self.error=''
        except Exception:
            options=[]
            self.error='暂时无法读取 Windows 网络类型。请检查网络后刷新，本机仍可学习。'
        if self.current and (self.current not in options or not self.listener.thread.is_alive()):
            self._end()
            if not self.remembered:self.warning='网络或地址有变化，本次家庭访问已关闭。'
        if resume and self.remembered and not self.current and not self.quit.is_set():
            self._resume(options)
        self.voice.check()
        self.checked_at=started
        return options

    def _watch(self):
        while not self.quit.wait(NETWORK_POLL_SECONDS):
            with self.changed:
                if self.quit.is_set():return
                if self.current or self.remembered:
                    self._scan()

    def allows(self,server,client):
        active=self.current
        if not active or self.quit.is_set() or not active.accepts(server,client):return False
        # A different Wi-Fi can assign the same IP before the next poll.
        # Never block a listener's shutdown by taking the lifecycle lock here.
        try:
            if self.discover is query_windows:
                if active.identity not in _connected().values():return False
            elif active not in self.discover():return False
        except Exception:
            return False
        return self.current is active and not self.quit.is_set() and time.monotonic()-self.checked_at<12

    def _remember(self,key):
        with self.store.connect(True,True) as c:set_value(c,'lan',key)
        self._desired=key

    def _open(self,interface):
        assert interface.private
        listener=Listener(self.app,bind(interface.address,self.port))
        listener.start()
        self.listener=listener
        self.current=interface

    def _end(self):
        self.current=None
        self.voice.close()
        if self.listener:
            self.listener.close()
            self.listener=None
        with self.store.connect(True,True) as c:
            c.execute("DELETE FROM sessions WHERE device IN (SELECT id FROM devices WHERE local=0)")
            c.execute("UPDATE devices SET state='expired' WHERE local=0 AND state='pending'")
    def _status(self,options):
        address=self.current.address if self.current else ''
        url=f'http://{address}:{self.port}/' if address else ''
        return dict(address=address,choices=[a.public() for a in options],port=self.port,canStop=True,
                    url=url,qr=qr_rows(url) if url else [],error=self.error or self.warning,
                    remember=self.remembered,preferred=self.preferred,
                    folder=str(self.store.root),localURL=self.local_url,voice=self.voice.status())
    def status(self):
        with self.changed:return self._status(self._scan())
    def change(self,address,remember=False):
        with self.changed:
            insist(not self.quit.is_set(),'服务正在退出。')
            options=self._scan(resume=False)
            if address:
                selected=next((a for a in options if a.address==address and a.private),None)
                insist(selected,"请选择列表中的家庭专用网络。公用网络仅可本机使用。")
                if self.current!=selected:
                    self._end()
                    self._remember('')
                    try:self._open(selected)
                    except OSError:
                        insist(False,"这个网络地址暂时不可用，可能是端口冲突。请换一个网络，或重启学堂再试。",409)
                    self.voice.forget_auto()
                elif not remember:self.voice.forget_auto()
                self._remember(selected.key if remember else '')
            else:
                self._end()
                self._remember('')
                self.voice.forget_auto()
            self.warning=''
            return self._status(options)
    def stop(self):
        self.quit.set()
    def close(self):
        self.stop()
        if self.monitor:self.monitor.join(3)
        with self.changed:
            self._end()
            with self.store.connect(True,True) as c:c.execute("DELETE FROM sessions")

