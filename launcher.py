"""Windows entry point. Never changes the firewall, system network profile or startup items."""
from __future__ import annotations
import argparse
from contextlib import contextmanager, suppress
import http.client
import json
import logging
import os
from pathlib import Path
import sys
import time

from school.network import Household, Listener, DEFAULT_PORT, bind
from school.storage import default_dir, setting
from school.web import create_app

@contextmanager
def first_instance(root):
    """The OS releases the one-byte file lock even after an abnormal exit."""
    with (root/'instance.lock').open('a+b') as stream:
        if stream.tell()==0:
            stream.write(b'1')
            stream.flush()
        stream.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:yield True
        finally:
            if os.name=='nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(stream.fileno(),fcntl.LOCK_UN)

def find_running(state):
    # An occupied port alone is not proof that the browser would open our service.
    for _ in range(65):
        connection=None
        try:
            meta=json.loads(state.read_text(encoding='utf8'))
            port=int(meta['port'])
            if not 1024<=port<=65535:return
            connection=http.client.HTTPConnection('127.0.0.1',port,timeout=.4)
            connection.request("GET","/api/ping")
            reply=connection.getresponse()
            if reply.status==200:
                ping=json.loads(reply.read(512))
                if ping.get('service')=='qingtuan-study' and ping['instance']==meta['instance']:
                    return f'http://127.0.0.1:{port}/'+('#parent' if ping.get('needsSetup',meta.get('setup')) else '')
        except (OSError,ValueError,http.client.HTTPException,KeyError,TypeError,AttributeError):
            pass
        finally:
            if connection:connection.close()
        time.sleep(.12)

def message(body):
    if sys.stderr:print(body,file=sys.stderr,flush=True)
    elif os.name=='nt':
        import ctypes
        ctypes.windll.user32.MessageBoxW(0,body,'青团学堂',0x40)

def launch(url,quiet):
    if sys.stdout:print(url,flush=True)
    if quiet:return
    try:
        if sys.platform=='win32':os.startfile(url)
        else:
            import webbrowser
            webbrowser.open(url)
    except OSError:message('学堂已经启动。请在浏览器中打开\n'+url)

def loopback(port):
    if not 1024<=port<=65535:raise ValueError('请选择有效端口。')
    for p in range(port,min(65536,port+20)):
        try:return bind('127.0.0.1',p)
        except OSError:pass
    return bind('127.0.0.1',0)

def run(root,preferred,no_browser=False):
    root.mkdir(parents=True,exist_ok=True)
    state=root/'running.json'
    with first_instance(root) as first:
        if not first:
            url=find_running(state)
            if not url:raise RuntimeError('学堂正在启动或退出，请稍后再打开。')
            launch(url,no_browser)
            return
        with loopback(preferred) as handle:
            port=handle.getsockname()[1]
            household=Household(port,preferred=preferred)
            app=create_app(root,network=household)
            household.attach(app)
            server=Listener(app,handle)
            try:
                server.start()
                with app.state.store.connect(True) as c:
                    need_setup=not bool(setting(c,'secret'))
                state_tmp=state.with_name('starting.tmp')
                state_tmp.write_text(json.dumps(dict(pid=os.getpid(),port=port,
                                  instance=app.state.instance,setup=need_setup)),encoding='utf8')
                os.replace(state_tmp,state)
                page='#parent' if need_setup else ''
                if preferred!=port:page='#parent/settings'
                launch(household.local_url+page,no_browser)
                while not household.quit.wait(.5):
                    if not server.thread.is_alive():raise RuntimeError('服务已中断。请再启动一次学堂。')
            except KeyboardInterrupt:pass
            finally:
                with suppress(FileNotFoundError):state.unlink()
                household.close()
                server.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--port',type=int,default=DEFAULT_PORT)
    parser.add_argument('--data-dir',type=Path,default=default_dir())
    parser.add_argument('--preview',action='store_true',help='Use isolated browser cookies for a separate test directory')
    args=parser.parse_args()
    if args.preview:
        if args.data_dir.resolve()==default_dir().resolve():
            parser.error('--preview 需要独立的 --data-dir 目录')
        # Browsers share cookies across ports on the same host.
        from school import access
        access.DEVICE=f'qt_preview_device_{args.port}'
        access.PARENT=f'qt_preview_parent_{args.port}'
    # No access log. In particular, no child answers or parent credentials in the diagnostics.
    logging.basicConfig(handlers=[logging.NullHandler()] if sys.stderr is None else None,level=logging.ERROR)
    try:run(args.data_dir.resolve(),args.port,args.no_browser)
    except Exception as exc:
        detail=str(exc) if isinstance(exc,(RuntimeError,ValueError)) else type(exc).__name__
        text=f'学堂暂时无法启动。\n{detail}\n\n请确认程序已经完整解压、数据文件夹可写。\n{args.data_dir}\n如果刚退出，稍等几秒后再试。'
        with suppress(OSError):(args.data_dir/'startup-error.txt').write_text(text,encoding='utf8')
        if not args.no_browser:message(text)
        if sys.stderr:raise
        return 1
    return 0

if __name__=='__main__':raise SystemExit(main())

