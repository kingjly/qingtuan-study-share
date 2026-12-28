"""Isolated, offline browser exercise of the specialty flows."""
from browser_flow import serve, sync_playwright, expect, assert_width, ROOT, click
from browser_family import unlock
import tempfile,sys,argparse
from pathlib import Path

def flow(engine='chromium',screens=None):
    with tempfile.TemporaryDirectory(prefix='training-') as tmp, serve(tmp) as (url,s), sync_playwright() as pw:
        folder=Path(screens)/'training' if screens else ROOT/'.work'/'training-browser'/engine
        folder.mkdir(exist_ok=True,parents=True)
        b=getattr(pw,engine).launch()
        errors=[]
        def page(width,height):
            p=b.new_page(viewport=dict(width=width,height=height),has_touch=True,locale='zh-CN',is_mobile=engine!='firefox' and width<1000)
            p.set_default_timeout(8500)
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('response',lambda r:errors.append(str(r.status)+' '+r.url) if r.status>=400 else None)
            def guard(r):
                if r.request.url.startswith(url):r.continue_()
                else:errors.append(r.request.url);r.abort()
            p.route('**/*',guard)
            return p
        pc=page(1280,900)
        pad=page(768,1000)
        phone=page(360,780)
        def shot(p,key):
            assert_width(p)
            p.screenshot(path=str(folder/(key+'.png')),full_page=True)
        try:
            unlock(pc,url,first=True)
            pc.locator('.pick').first.wait_for()
            for sub,code in [('c','ca0801'),('m','ma0901'),('e','ea0401')]:
                group=pc.locator('.parent-panel.'+sub)
                group.locator('.pick select').last.select_option(s.bycode[code])
                group.locator('.soft').click()
                expect(group.locator('.active-class')).to_contain_text(s.lessons[s.bycode[code]]['title'])
            pc.goto(url+'#parent/tasks')
            pc.locator('a[href^="#parent/training/"]').click()
            pc.locator('.train-tabs .m').click()
            pc.locator('.train-tile').first.click()
            click(pc,'补因数');click(pc,'6');click(pc,'7')
            pc.locator('.train-preview').click()
            pc.locator('.train-item').first.wait_for()
            pc.get_by_role('button',name='指定',exact=True).first.click()
            pc.get_by_role('button',name='指定',exact=True).first.click()
            pc.get_by_role('button',name='换题',exact=True).nth(3).click()
            pc.locator('.train-bank button:enabled').first.click()
            expect(pc.locator('.train-preview')).to_contain_text('已指定 3')
            shot(pc,'parent')
            click(pc,'加入家长任务')
            pc.get_by_text('查看安排',exact=True).click()
            expect(pc.locator('.planned').first).to_contain_text('补因数')
            pad.goto(url+'#today')
            pad.locator('.train-launch[href="#training"]').wait_for()
            shot(pad,'today')
            pad.locator('.quest button').first.click()
            pad.locator('.number-entry input').wait_for()
            click(pad,'给我提示')
            pad.locator('.feedback').wait_for()
            with s.store.connect() as c:
                q=c.execute("SELECT snapshot FROM work WHERE level=1").fetchone()
                import json
                ans=json.loads(q[0])['answer']
            pad.locator('.number-entry input').fill(ans)
            click(pad,'确定')
            pad.locator('.feedback.positive').wait_for()
            phone.goto(url+'#today')
            expect(phone.locator('.quest button').first).to_contain_text('1 / 5')
            phone.locator('.quest button').first.click()
            phone.locator('.number-entry input').wait_for()
            shot(phone,'continue')
            phone.goto(url+'#today')
            phone.locator('.train-launch[href="#training"]').click()
            phone.locator('.train-grid').wait_for()
            shot(phone,'menu')
            phone.locator('a[href="#training/c/write"]').click()
            phone.get_by_role('searchbox').fill('海洋')
            expect(phone.locator('.train-actions')).to_contain_text('1 项')
            shot(phone,'write')
            phone.locator('.train-actions button').click()
            phone.locator('.train-check').wait_for()
            assert '海洋' not in phone.locator('.question').inner_text()
            click(phone,'完成后核对')
            expect(phone.locator('.train-check')).to_contain_text('海洋')
            click(phone,'我会了')
            phone.locator('.feedback.positive').wait_for()
            pc.goto(url+'#parent/skills')
            pc.locator('.train-report .check-row').first.wait_for()
            click(pc,'洋');click(pc,'再练一次')
            pc.locator('.train-success').wait_for()
            pc.locator('.train-evidence').filter(has_text='海洋').first.locator('summary').click()
            expect(pc.locator('.train-report')).to_contain_text('抽查需再练')
            shot(pc,'report')
            pad.goto(url+'#training/m')
            pad.locator('.train-grid').wait_for()
            shot(pad,'math')
            phone.goto(url+'#training/c/sound')
            click(phone,'平翘舌')
            phone.locator('.train-actions button').click()
            phone.locator('.option').first.wait_for()
            shot(phone,'listen')
            phone.locator('.hear button').first.click()
            phone.locator('.option').first.click()
            click(phone,'确定')
            phone.locator('.feedback').first.wait_for()
            for sub,t in [('e','vocab'),('e','listen'),('m','times')]:
                phone.goto(url+'#training/'+sub+'/'+t)
                phone.locator('.train-actions').wait_for()
                if t=='vocab':click(phone,'看图说词')
                if t=='times':click(phone,'看图与列式')
                if t=='listen':
                    phone.locator('.train-fields select').last.select_option('ea04')
                    phone.get_by_role('searchbox').fill('pumpkin')
                    click(phone,'基础')
                    expect(phone.locator('.train-actions')).to_contain_text('1 项')
                phone.locator('.train-actions button').click()
                phone.locator('.question').wait_for()
                shot(phone,t)
                if t=='listen':
                    assert 'pumpkin' not in phone.locator('.question').inner_text().lower()
                    expect(phone.locator('.option[aria-pressed=true]')).to_have_count(0)
                    phone.locator('.hear button').first.click()
                    phone.locator('.option').filter(has_text='南瓜').click()
                    click(phone,'确定')
                    phone.locator('.feedback.positive').wait_for()
            for w in (320,390,768,1100):
                phone.set_viewport_size(dict(width=w,height=800))
                phone.goto(url+'#training/m/times')
                phone.locator('.train-actions button:enabled').wait_for()
                assert_width(phone)
            assert not errors,errors
            print(engine,'training OK',flush=True)
        except Exception:
            for i,p in enumerate([pc,pad,phone]):
                print(p.url,p.locator('body').inner_text()[:240])
                p.screenshot(path=str(folder/f'error{i}.png'),full_page=True)
            print(errors)
            raise
        finally:b.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('browser',nargs='?',default='chromium')
    parser.add_argument('--engine')
    parser.add_argument('--screens')
    args=parser.parse_args()
    flow(args.engine or args.browser,args.screens)

