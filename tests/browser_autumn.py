"""The twenty-four tasks of two whole rounds, via real browser input."""
from browser_flow import *

def run(kind,screens):
    with tempfile.TemporaryDirectory(prefix='二上专项 ') as tmp, sync_playwright() as pw, serve(tmp) as (url,s):
        engine=getattr(pw,kind)
        browser=engine.launch(executable_path=engine.executable_path)
        errors=[]
        p=browser.new_page(viewport=dict(width=1200,height=900),has_touch=True,locale='zh-CN')
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(6800)
        try:
            for book in ('ma','ea','ca'):
                p.goto(url+'#autumn/'+book)
                expect(p.locator('.print-hub')).to_have_attribute('href','/booklets/'+book+'.pdf')
                expect(p.locator('.final-form')).to_have_count(2)
                assert_width(p)
                picture(p,screens,'期末闯关-'+book)
                response=p.request.get(url+'booklets/'+book+'.pdf')
                assert response.headers['content-type']=='application/pdf' and response.body().startswith(b'%PDF')
                if book=='ca':
                    p.locator('.focus-config select').first.select_option('ca08')
                    p.locator('.focus-track button').first.click()
                    p.locator('.question').wait_for()
                    with s.store.connect() as c:
                        assert all(s.items[k]['lesson'].startswith('ca08') for k in s.home(c)['resume']['items'])
                    break
                p.set_viewport_size(dict(width=360,height=800))
                p.locator('.final-form .primary').click()
                p.locator('.question').wait_for()
                with s.store.connect() as c:
                    plan=s.home(c)['resume']
                    assert plan['series']=='form1' and len(plan['items'])==12
                for i,item in enumerate(plan['items']):
                    q=s.items[item]
                    expect(p.locator('.question h1')).to_have_text(q['prompt'])
                    assert_width(p)
                    if i<2:picture(p,screens,book+'-小问'+str(i))
                    if q['kind']=='open':
                        p.locator('.family-example summary').click()
                        expect_text(p,q['model'])
                        p.locator('.practice-check input').check()
                        click(p,'完成这一项')
                    else:
                        if q['kind']=='parts':
                            solve_parts(p,q)
                            if book=='ma' and i==0:
                                p.locator('.field-number').nth(1).fill('99')
                                click(p,'确定')
                                expect(p.locator('.sub-task.reconsider')).to_have_count(1)
                                expect(p.locator('.field-number').first).to_have_value('3')
                                picture(p,screens,'只订正第二处')
                                p.locator('.field-number').nth(1).fill('5')
                        else:
                            assert q['kind']=='order'
                            if i==1:sound(p)
                            for name in q['answer'].split(' → '):
                                p.locator('.sorting').get_by_role('button',name=name,exact=True).click()
                        click(p,'确定')
                    p.locator('.positive').wait_for()
                    assert_width(p)
                    click(p,'看看收获' if i==11 else '下一项')
                expect_text(p,'12 项已完成')
                click(p,'回到专项与闯关')
                expect_text(p,'今天独立答对 '+('9' if book=='ma' else '10')+' 道 · 自查 2 项')
                picture(p,screens,'闯关完成-'+book)
                assert_width(p)
            assert not errors,errors
            print(kind,'甲组全程、错处保留、听图、家庭活动、专项范围与三本打印版通过')
        finally:browser.close()

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--engine',default='chromium')
    a.add_argument('--screens',type=Path)
    options=a.parse_args()
    run(options.engine,options.screens)
