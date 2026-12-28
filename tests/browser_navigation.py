"""Visible keyboard focus, small layouts, independent navigation and offline parent lock."""
from browser_flow import *
import re
from browser_family import unlock

def reach(page,selector,limit=32,reverse=False):
    expect(page.locator(selector).first).to_be_visible()
    for _ in range(limit):
        if page.evaluate("s=>document.activeElement?.matches(s)",selector):
            focused=page.locator(':focus')
            style=focused.evaluate("e=>[getComputedStyle(e).outlineStyle,parseFloat(getComputedStyle(e).outlineWidth)]")
            assert style[0]!='none' and style[1]>=2,(selector,style)
            return
        page.keyboard.press("Shift+Tab" if reverse else "Tab")
    raise AssertionError((selector,page.evaluate("()=>document.activeElement.outerHTML.slice(0,130)")))
def follow(page,selector,**opts):
    reach(page,selector,**opts)
    page.keyboard.press('Enter')
def check_main(page):
    assert_width(page)
    assert page.locator('main:visible').count()==1
    missing=page.evaluate("""()=>[...document.querySelectorAll('button, a[href], input:not([type=hidden]), select, summary')]
    .filter(e=>e.getClientRects().length&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')&&
       !(e.textContent||'').trim()&&!e.closest('label')&&!e.title).map(e=>e.outerHTML.slice(0,110))""")
    assert not missing,missing[:3]

def run(kind="chromium",screens=None):
    exceptions=[];outside=[]
    with tempfile.TemporaryDirectory(prefix="青团键盘操作 ") as tmp,sync_playwright() as pw,serve(tmp) as (url,study):
        engine=getattr(pw,kind)
        b=engine.launch(executable_path=engine.executable_path)
        ctx=b.new_context(viewport=dict(width=1440,height=900),locale='zh-CN',reduced_motion='reduce')
        def local(route):
            if route.request.url.startswith(url):route.continue_()
            else:outside.append(route.request.url);route.abort()
        ctx.route("**/*",local)
        p=ctx.new_page()
        p.set_default_timeout(9000)
        p.on('pageerror',lambda e:exceptions.append(str(e)))
        p.on('dialog',lambda d:d.dismiss())
        try:
            p.goto(url)
            p.locator('.quest').first.wait_for()
            check_main(p)
            if kind=='chromium':
                reach(p,'.river button.start')
                picture(p,screens,'键盘焦点-电脑')
                p.keyboard.press('Enter')
                p.locator('.question').wait_for()
                expect(p.locator('h1')).to_be_focused()
                follow(p,'button.option[data-value="pó"]')
                follow(p,'.question form button.primary')
                expect_text(p,'答对啦')
                expect(p.locator('.play-count .meter')).to_have_attribute('aria-valuenow','1')
                follow(p,'header .back',reverse=True)
                expect_text(p,'继续学习')
                follow(p,'nav a[href="#collection"]')
                expect(p.locator('.stamp.won')).to_have_count(1)
                print(kind,'键盘开始、独立答题、焦点、进度和获得贴纸通过',flush=True)
            else:
                click(p,'收集册')
                expect_text(p,'收集到 0 / 8 枚')
            p.set_viewport_size(dict(width=320,height=670))
            check_main(p)
            picture(p,screens,'收集册-小屏')
            click(p,'错题本')
            expect_text(p,'这儿还没有错题')
            check_main(p)
            click(p,'去选一课')
            p.locator('.explore').wait_for()
            f=p.get_by_role('searchbox')
            f.fill('没有这一课')
            expect_text(p,'没有找到这一课')
            click(p,'清空搜索')
            click(p,'下册')
            expect(p.locator('.lesson-link').first).to_have_attribute('href',re.compile('#lesson/cb'))
            click(p,'英语')
            expect(p.locator('.lesson-link').first).to_have_attribute('href',re.compile('#lesson/eb'))
            expect(p.locator('.lesson-link').first).to_contain_text("Where's Kitty?")
            f.fill('Summer')
            expect(p.locator('.lesson-link').first).to_contain_text('Summer')
            expect(p.locator('.search-results')).to_contain_text('找到')
            expect(p.locator('.compact-units')).to_have_count(0)
            check_main(p)
            picture(p,screens,'下册找课-小屏')
            p.locator('.lesson-link').first.click()
            expect(p.locator('.path>button')).to_have_count(4)
            check_main(p)
            click(p,'回到课程')
            expect(p.locator('.compact-units select')).to_have_value('Unit 7 Summer')
            click(p,'上册')
            expect(p.locator('.lesson-link').first).to_have_attribute('href',re.compile('#lesson/ea'))
            p.locator('.compact-units select').select_option('Unit 4 Autumn')
            p.locator('.lesson-link').first.click()
            expect_text(p,'Unit 4 Autumn')
            check_main(p)
            click(p,'回到课程')
            p.locator('.quick-review').click()
            expect_text(p,'这次练 5 题')
            check_main(p)
            print(kind,'320 宽搜索、空结果、上下册切换、返回单元和复习通过',flush=True)
            for w,h in [(320,670),(390,844),(768,1024),(1024,768),(1280,800)]:
                p.set_viewport_size(dict(width=w,height=h))
                p.goto(url+'#today')
                p.locator('.river').wait_for()
                check_main(p)
                if w in (320,390,768):picture(p,screens,f'今日-{w}')
            p.set_viewport_size(dict(width=640,height=400))
            p.locator('.quest button').nth(1).click()
            p.locator('.question').wait_for()
            # Emulate a reader enlarging the type without enlarging their window.
            p.evaluate("""()=>{const all=[...document.querySelectorAll('.play h1,.play p,.play button,.play .option b')];
                const sizes=all.map(e=>parseFloat(getComputedStyle(e).fontSize));all.forEach((e,i)=>e.style.fontSize=1.5*sizes[i]+'px')}""")
            check_main(p)
            picture(p,screens,'放大文字-装盒')
            click(p,'退出')
            p.locator('.quest').first.wait_for()
            p.set_viewport_size(dict(width=360,height=800))
            unlock(p,url,first=True)
            p.locator('.pick select').first.wait_for()
            check_main(p)
            click(p,'学习简报')
            p.locator('.report-top').wait_for()
            assert p.evaluate("!!sessionStorage.getItem('qingtuan:parent-tab')")
            ctx.set_offline(True)
            click(p,'锁定并返回学堂')
            expect(p.locator('.quest').first).to_be_visible(timeout=2500)
            assert not p.evaluate("!!sessionStorage.getItem('qingtuan:parent-tab')")
            click(p,'家长中心')
            expect(p.locator('input[type=password]')).to_be_visible()
            assert not p.locator('.report-subjects').count()
            ctx.set_offline(False)
            p.reload()
            expect(p.locator('input[type=password]')).to_be_visible()
            assert not p.locator('.report-subjects').count()
            assert p.request.get(url+'api/parent/overview').status==403
            print(kind,'视窗变化、放大文字、家长断网锁定、再进需口令通过',flush=True)
            assert not exceptions and not outside,(exceptions,outside)
        except Exception:
            print(p.url,p.locator("body").inner_text()[:365],exceptions,flush=True)
            picture(p,screens,'debug-导航')
            raise
        finally:b.close()
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--engine',default='chromium')
    args.add_argument('--screens',type=Path)
    options=args.parse_args()
    run(options.engine,options.screens)

