"""Run the built application over real HTTP in two isolated Chromium sessions."""
from __future__ import annotations
import argparse,os,json,socket,sys,threading,time,tempfile,sqlite3
from pathlib import Path
from contextlib import contextmanager,closing
from playwright.sync_api import sync_playwright,expect
import uvicorn
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from school.web import create_app

@contextmanager
def serve(tmp,**kwargs):
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    app=create_app(tmp,**kwargs)
    server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=port,log_level="error",proxy_headers=False,access_log=False))
    def run_server():
        import asyncio
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:runner.run(server.serve())
    t=threading.Thread(target=run_server,daemon=True)
    t.start()
    for _ in range(120):
        if server.started:break
        time.sleep(.04)
    assert server.started
    try:yield f"http://127.0.0.1:{port}/",app.state.study
    finally:
        server.should_exit=True
        t.join(8)
        assert not t.is_alive()

def assert_width(page):
    result=page.evaluate("""()=>[document.documentElement.scrollWidth,innerWidth]""")
    assert result[0]<=result[1]+1,(page.url,result)
def click(p,text,touch=False):
    el=p.get_by_text(text,exact=True).first
    (el.tap if touch else el.click)()
def expect_text(p,text):
    expect(p.get_by_text(text,exact=False).first).to_be_visible()
def entry(p,i,touch=False):
    target=p.locator(".quest button").nth(i)
    (target.tap if touch else target.click)()
    p.locator('.question').wait_for()
def submit(p,text,touch=False):
    click(p,text,touch)
    click(p,'确定',touch)
def solve_parts(p,q):
    fields=p.locator('.sub-task')
    expect(fields).to_have_count(len(q['fields']))
    for i,answer in enumerate(q['answer'].split(' ｜ ')):
        field=fields.nth(i)
        if q['fields'][i]['options']:
            next(button for button in field.locator('.field-opt').all() if button.get_attribute('data-value')==answer).click()
        else:field.locator('input').fill(answer)
def sound(p):
    a=p.locator('audio').first
    p.locator('.audio-btn').first.click()
    expect(a).to_have_js_property("ended",True,timeout=9500)
    assert a.evaluate("a=>a.duration>0.35")
def picture(p,dest,name):
    if dest:
        dest.mkdir(parents=True,exist_ok=True)
        p.screenshot(path=dest/(name+'.png'),full_page=True,animations='disabled')
def check_db(tmp,query):
    with closing(sqlite3.connect(Path(tmp)/'study.sqlite3')) as c:return c.execute(query).fetchone()[0]
def run(kind="chromium",screens=None):
    external=[]
    errors=[]
    with tempfile.TemporaryDirectory(prefix='青团 学习试用 ') as tmp, sync_playwright() as pw:
      engine=getattr(pw,kind)
      with serve(tmp) as (url,study):
        b=engine.launch(executable_path=engine.executable_path)
        def session(w,h,touch=True):
            ctx=b.new_context(viewport=dict(width=w,height=h),has_touch=touch,locale="zh-CN",is_mobile=touch and kind!="firefox")
            def boundary(route):
                if not route.request.url.startswith(url):
                    external.append(route.request.url)
                    route.abort()
                else:route.continue_()
            ctx.route("**/*",boundary)
            p=ctx.new_page()
            p.set_default_timeout(5200)
            p.on('pageerror',lambda error:errors.append(str(error)))
            p.goto(url)
            p.locator('.quest').first.wait_for()
            assert_width(p)
            return p
        phone=session(360,800)
        picture(phone,screens,'首页-手机')
        p=session(1024,768)
        desktop=session(1366,830,False)
        picture(desktop,screens,'首页-电脑')
        picture(p,screens,'首页-平板')
        entry(p,0,True)
        submit(p,'pó',True)
        expect_text(p,'答对啦')
        click(p,'退出',True)
        phone.reload()
        expect_text(phone,'继续学习')
        click(phone,'继续学习',True)
        expect_text(phone,'山（')
        assert_width(phone)
        submit(phone,'雀',True)
        expect_text(phone,'答对啦')
        print(kind,'语文与续学通过',flush=True)
        entry(desktop,1)
        sound(desktop.locator('.read-question'))
        assert check_db(tmp,"SELECT COUNT(*) FROM work WHERE subject='m' AND (level>0 OR tries>0 OR finished IS NOT NULL)")==0
        click(desktop,'装满一盒')
        expect_text(desktop,'1 盒 · 剩 10 个')
        submit(desktop,'2 盒，剩 6 个')
        expect_text(desktop,'给你一点提示')
        assert not desktop.locator('.pack-box').count()
        submit(desktop,'4 盒，剩 0 个')
        expect_text(desktop,'看看这个例子')
        assert desktop.locator('.pack-box').count()==2
        picture(desktop,screens,'装盒图解')
        submit(desktop,'3 盒，剩 2 个')
        expect_text(desktop,'这次做对啦')
        click(desktop,'下一项')
        expect_text(desktop,'17 个青团')
        click(desktop,'退出')
        print(kind,'装盒与提示通过',flush=True)
        entry(p,2,True)
        sound(p)
        picture(p,screens,'秋天听辨')
        assert check_db(tmp,"SELECT COUNT(*) FROM work WHERE subject='e' AND finished IS NOT NULL")==0
        submit(p,'苹果',True)
        expect_text(p,'答对啦')
        click(p,'下一项')
        expect_text(p,'听一听')
        # Network failure before delivery.
        p.context.set_offline(True)
        submit(p,'南瓜',True)
        expect_text(p,'待保存')
        assert check_db(tmp,"SELECT COUNT(*) FROM work WHERE subject='e' AND finished IS NOT NULL")==1
        p.context.set_offline(False)
        p.wait_for_selector('.positive',timeout=15000)
        click(p,'下一项')
        # Save succeeds on host but client receives no acknowledgement.
        def lost(route):
            response=route.fetch()
            assert response.ok
            route.abort()
        p.route("**/api/event",lost,times=1)
        submit(p,'梨',True)
        expect_text(p,'待保存')
        click(p,'重连')
        p.wait_for_selector('.positive',timeout=15000)
        assert check_db(tmp,"SELECT COUNT(*) FROM attempts a JOIN work w ON w.id=a.work WHERE subject='e'")==3
        click(p,'看看收获')
        expect_text(p,'这一关完成啦')
        print(kind,'英语播放、断连和丢失回执通过',flush=True)
        p.goto(url+"#lesson/"+study.bycode["ca0302"])
        click(p,'课前预习')
        sound(p)
        assert check_db(tmp,"SELECT COUNT(*) FROM work WHERE result='speak'")==0
        p.locator('.practice-check input').check()
        click(p,'完成这一项')
        expect_text(p,'完成啦')
        assert check_db(tmp,"SELECT COUNT(*) FROM work WHERE result='speak'")==1
        assert_width(p)
        assert not external,external
        assert not errors,errors
        b.close()
        print(kind,'中文本地听读和自评通过，外部请求 0',flush=True)
      with serve(tmp) as (url,study):
        b=engine.launch(executable_path=engine.executable_path)
        p=b.new_page()
        p.goto(url)
        expect_text(p,'6 / 9 项')
        b.close()
        print(kind,'重启后 6/9 通过',flush=True)
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--engine",default='chromium')
    a.add_argument("--screens",type=Path)
    options=a.parse_args()
    run(options.engine,options.screens)

