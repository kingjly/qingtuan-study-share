"""A simulated home interface on a second loopback IP. No traffic leaves the host."""
from contextlib import contextmanager
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from school.network import Household,Interface,Listener,bind
from school.web import create_app

MOCK = Interface('127.0.0.2',8,'家庭测试 Wi-Fi','sample-id',True)
PUBLIC = Interface('127.0.0.3',8,'公用测试网络','sample-2',False)

@contextmanager
def household(root,choices=None):
    if choices is None:choices=[MOCK,PUBLIC]
    with bind('127.0.0.1',0) as sock:
        port=sock.getsockname()[1]
        net=Household(port,preferred=port,discover=lambda:list(choices))
        app=create_app(root,network=net)
        net.attach(app)
        server=Listener(app,sock)
        server.start()
        try:yield net.local_url,net,app
        finally:
            net.close()
            server.close()
            assert not server.thread.is_alive()

