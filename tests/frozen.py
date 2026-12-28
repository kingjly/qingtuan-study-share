"""Start the archived Windows program in a clean path, without Python or Node on PATH."""
from browser_flow import *
import subprocess
import zipfile
import hashlib
from browser_family import unlock
from school.network import bind
import httpx

def read_active(root):
    return json.loads((root/'running.json').read_text('utf8'))
def spawn(exe,data,port):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('PYTHON','VIRTUAL_ENV','NODE_','CONDA','PIP_','_PYI'))}
    env['PATH']=''
    return subprocess.Popen([str(exe),'--data-dir',str(data),'--port',str(port),'--no-browser'],
                          cwd=exe.parent,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
@contextmanager
def boot(exe,data,port):
    p=spawn(exe,data,port)
    try:
        for _ in range(180):
            if (data/'running.json').exists():break
            if p.poll() is not None:
                path=data/'startup-error.txt'
                raise AssertionError(path.read_text('utf8') if path.exists() else 'exit '+str(p.returncode))
            time.sleep(.1)
        meta=read_active(data)
        assert meta['pid']==p.pid
        with httpx.Client(base_url=f"http://127.0.0.1:{meta['port']}",trust_env=False,timeout=15,
                 headers={'x-qingtuan':'home'}) as c:
            assert c.get('/api/ping').json()['instance']==meta['instance']
            yield p,c,meta
            assert p.wait(12)==0
            assert not (data/'running.json').exists()
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(5)

def test_zip(path,screens=None):
    with tempfile.TemporaryDirectory(prefix="家里的 学习电脑 ") as wd:
        tmp=Path(wd)
        data=tmp/'二年级 家庭记录'
        path=Path(path)
        print('测试压缩包',path.name,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
        with zipfile.ZipFile(path) as z:
            assert not z.testzip()
            for name in z.namelist():
                assert name.startswith('青团学堂/') and '..' not in name and not name.endswith(('.db','.log','.sqlite3'))
            z.extractall(tmp/'解压后 启动')
        exe=tmp/'解压后 启动'/'青团学堂'/'青团学堂.exe'
        inside=exe.parent/'_internal'
        pack=json.loads((inside/'content/courses.json').read_text('utf8'))
        assert len(pack['books'])==6 and len(pack['lessons'])==212
        for f in ['client/dist','content','media']:
            assert {s.relative_to(inside/f) for s in (inside/f).rglob('*') if s.is_file()}=={s.relative_to(ROOT/f) for s in (ROOT/f).rglob('*') if s.is_file()}
            for file in (inside/f).rglob('*'):
                if file.is_file():assert file.read_bytes()==(ROOT/file.relative_to(inside)).read_bytes()
        play={l['code']:l['id'] for l in pack['lessons'].values()}
        # Simulate a busy preferred local port. No non-loopback bind here or in the application.
        with bind('127.0.0.1',0) as occupied:
            occupied.listen(1)
            preferred=occupied.getsockname()[1]
            with boot(exe,data,preferred) as (host,c,metadata):
                assert metadata['port']!=preferred and metadata['setup']
                gate=c.get('/api/gate').json()
                assert gate['preferred']==preferred and gate['port']==metadata['port']
                again=spawn(exe,data,preferred)
                assert again.wait(16)==0 and read_active(data)==metadata
                print('中文带空格的解压目录，空 PATH，冲突备用端口与单实例通过',flush=True)
                assert c.get('/api/gate').json()['local']
                assert c.post('/api/unlock',json={'pin':'pack-check','action':'setup'}).is_success
                n=c.get('/api/parent/network').json()
                print('Windows 配置文件读取',[(a['private'],a['prefix']) for a in n['choices']],n['error'],flush=True)
                assert not n['error'] and not n['address'] and n['canStop']
                assert c.get('/').is_success
                assert c.get('/data/study.sqlite3').status_code==404
                assert c.get('/content/courses.json').status_code==404
                assert c.get('/docs').status_code==404
                url=n['localURL']
                assert url==f"http://127.0.0.1:{metadata['port']}/"
                mistakes=[];requests=[]
                with sync_playwright() as pw:
                    b=pw.chromium.launch(executable_path=pw.chromium.executable_path)
                    ctx=b.new_context(viewport={'width':1024,'height':768},is_mobile=True,has_touch=True,locale='zh-CN')
                    def offline(route):
                        if route.request.url.startswith(url):route.continue_()
                        else:requests.append(route.request.url);route.abort()
                    ctx.route('**/*',offline)
                    t=ctx.new_page()
                    t.on('pageerror',lambda e:mistakes.append(str(e)))
                    t.goto(url)
                    t.locator('.quest').first.wait_for()
                    entry(t,2,True)
                    sound(t)
                    submit(t,'苹果',True)
                    expect_text(t,'答对啦')
                    click(t,'下一项',True)
                    sound(t)
                    submit(t,'南瓜',True)
                    expect_text(t,'答对啦')
                    t.goto(url+'#lesson/'+play['ca0302'])
                    click(t,'课前预习')
                    sound(t);sound(t)
                    t.locator('.practice-check input').check()
                    click(t,'完成这一项')
                    expect_text(t,'完成啦')
                    t.goto(url+'#lesson/'+play['cb0601'])
                    click(t,'练习')
                    t.locator('.question').wait_for()
                    assert_width(t)
                    unlock(t,url,'pack-check')
                    t.locator('.report-top').wait_for()
                    picture(t,screens,'独立包简报-平板')
                    click(t,'家庭设置')
                    t.locator('.host-line').wait_for()
                    expect_text(t,'已自动改用')
                    assert_width(t)
                    assert not mistakes and not requests,(mistakes,requests)
                    b.close()
                assert c.get('/api/parent/backup').content.startswith(b'SQLite')
                home=c.get('/api/home').json()
                assert home['stats']['spoken']==1 and home['stats']['done']==3
                assert c.post('/api/parent/stop').is_success
        # Restart the same family store using a newly unzipped executable.
        with zipfile.ZipFile(path) as z:z.extractall(tmp/'另一个 启动位置')
        changed=tmp/'另一个 启动位置'/'青团学堂'/'青团学堂.exe'
        with boot(changed,data,preferred) as (host,c,m):
            assert not m['setup'] and m['port']==preferred
            assert c.get('/api/gate').json()['setup']
            assert c.get('/api/home').json()['stats']==home['stats']
            assert c.get('/api/parent/overview').status_code==403
            assert c.post('/api/unlock',json={'pin':'pack-check'}).is_success
            assert c.post('/api/parent/stop').is_success
        print('离线中英文首次播放及切换、跟读、报告、停止和更换程序目录后重启通过，无外站请求',flush=True)
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('archive',nargs='?',type=Path)
    args.add_argument('--screens',type=Path)
    a=args.parse_args()
    test_zip(a.archive or Path((ROOT/'.work/candidate.txt').read_text('utf8')),a.screens)

