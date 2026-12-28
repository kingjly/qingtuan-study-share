"""Upper revision over real HTTP. Count every mixed question against its original course."""
from browser_flow import *
from school.reports import summary
def run(kind='chromium',screens=None):
    with tempfile.TemporaryDirectory(prefix='期末复习 ') as tmp, sync_playwright() as pw, serve(tmp) as (url,s):
        engine=getattr(pw,kind)
        browser=engine.launch(executable_path=engine.executable_path)
        with s.store.connect(write=True) as c:
            s.set_position(c,'c',s.bycode['ca0302'])
            s.set_position(c,'m',s.bycode['ma0901'])
        p=browser.new_page(viewport=dict(width=360,height=800),has_touch=True,is_mobile=kind!='firefox',locale='zh-CN')
        err=[]
        p.on('pageerror',lambda e:err.append(str(e)))
        p.set_default_timeout(6800)
        try:
            p.goto(url)
            click(p,'期末复习',True)
            expect_text(p,'学到《5 去外婆家》')
            assert_width(p)
            picture(p,screens,'期末复习-手机')
            click(p,'英语',True)
            click(p,'选单元',True)
            p.locator('.revision-options select').select_option('ea04')
            picture(p,screens,'复习秋天-手机')
            click(p,'开始复习',True)
            p.locator('.question').wait_for()
            with s.store.connect() as c:plan=s.home(c)['resume']
            assert plan['scope']=='ea04' and plan['book']=='ea'
            assert len(plan['items'])==5
            for i,item in enumerate(plan['items']):
                q=s.items[item]
                assert q['lesson'].startswith('ea04')
                expect(p.locator('.question h1')).to_have_text(q['prompt'])
                expect(p.locator('.play-top div:nth-child(2) span')).to_have_text(s.lessons[q['lesson']]['title'])
                if q.get('listen'):sound(p)
                if q['kind']=='parts':solve_parts(p,q)
                elif q['kind']=='choice':
                    target=next(t for t in p.locator('.option').all() if t.get_attribute('data-value')==q['answer'])
                    target.tap()
                elif q['kind']=='order':
                    for v in q['answer'].split(' → '):p.locator('.sorting').get_by_role('button',name=v,exact=True).tap()
                else:raise ValueError(q['kind'])
                click(p,'确定',True)
                p.locator('.positive').wait_for()
                if i==1:
                    click(p,'退出',True)
                    expect_text(p,'还剩 3 题')
                    click(p,'接着练',True)
                elif i<4:click(p,'下一项',True)
            click(p,'看看收获',True)
            expect_text(p,'5 项已完成')
            picture(p,screens,'复习收获-手机')
            click(p,'回到期末复习',True)
            expect_text(p,'开始复习')
            click(p,'开始复习',True)
            p.locator('.question').wait_for()
            with s.store.connect() as c:
                report=summary(c,s,s.today())
                assert report['counts']['independent']==5
                assert not set(s.home(c)['resume']['items']).intersection(plan['items'])
                assert 'e' not in s.positions(c)
            click(p,'退出',True)
            p.set_viewport_size(dict(width=1024,height=768))
            click(p,'数学',True)
            expect_text(p,'学到《')
            picture(p,screens,'期末复习-横平板')
            click(p,'下册',True)
            assert_width(p)
            expect_text(p,'这里有还没学到的课')
            click(p,'回到选课',True)
            expect_text(p,'自由探索')
            assert_width(p)
            assert not err,err
            print(kind,'累计复习 5 题、退出续学、跨课计数、换组与课堂范围通过')
        finally:browser.close()
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--engine',default='chromium')
    a.add_argument('--screens',type=Path)
    options=a.parse_args()
    run(options.engine,options.screens)

