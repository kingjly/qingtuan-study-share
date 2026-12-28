from browser_flow import *
from datetime import datetime,timedelta
from school.storage import CN_TIME

def unlock(p,url,pin='家庭测验135',first=False):
    p.goto(url+'#parent')
    p.locator('input[type=password]').first.fill(pin)
    if first:p.locator('input[type=password]').last.fill(pin)
    p.locator('form .primary').click()
    p.locator('.parent-nav').wait_for()
def stats(p):
    return p.locator('.stat-grid strong').all_text_contents()
def flow(kind='chromium',screens=None):
    now=[datetime(2026,12,27,17,15,tzinfo=CN_TIME)]
    no_external=[]
    errors=[]
    with tempfile.TemporaryDirectory(prefix='青团 家长 ') as tmp, sync_playwright() as pw, serve(tmp,clock=lambda:now[0]) as (url,study):
        engine=getattr(pw,kind)
        b=engine.launch(executable_path=engine.executable_path)
        def session(w,h):
            ctx=b.new_context(viewport=dict(width=w,height=h),has_touch=True,locale='zh-CN',is_mobile=kind!='firefox' and w<1100)
            def fence(route):
              if not route.request.url.startswith(url):
                no_external.append(route.request.url)
                route.abort()
              else:route.continue_()
            ctx.route('**/*',fence)
            p=ctx.new_page()
            p.set_default_timeout(5700)
            p.on('pageerror',lambda e:errors.append(str(e)))
            return p
        pc=session(1366,860)
        pad=session(1024,768)
        p=session(360,800)
        try:
            unlock(pc,url,first=True)
            pc.locator('.pick').first.wait_for()
            for sub,code in [('c','ca0302'),('m','ma0901'),('e','ea0401')]:
                group=pc.locator('.parent-panel.'+sub)
                group.locator('.pick select').last.select_option(study.bycode[code])
                group.locator('.soft').click()
                expect(group.locator('.active-class')).to_contain_text(study.lessons[study.bycode[code]]['title'])
            picture(pc,screens,'课堂进度-电脑')
            assert_width(pc)
            click(pc,'锁定并返回学堂')
            expect_text(pc,'今日学习')
            pc.goto(url+'#parent')
            pc.locator('input[type=password]').wait_for()
            assert pc.request.get(url+'api/parent/overview').status==403
            print(kind,'三科进度保存与退出锁定通过',flush=True)
            unlock(p,url)
            p.locator('.report-subjects').wait_for()
            assert stats(p)==['0']*4
            assert_width(p)
            picture(p,screens,'家长空简报-手机')
            pad.goto(url+'#today')
            pad.locator('.preview-list summary').tap()
            pad.locator('.preview-list .e').tap()
            expect_text(pad,'课前预习')
            click(pad,'退出')
            expect_text(pad,'今日学习')
            pad.goto(url+'#lesson/'+study.bycode['ma0901'])
            click(pad,'课后复习',True)
            qs=study.lessons[study.bycode['ma0901']]['stages']['review']
            submit(pad,'2 盒，剩 6 个',True)
            expect_text(pad,'给你一点提示')
            submit(pad,'4 盒，剩 0 个',True)
            expect_text(pad,'看看这个例子')
            for i in range(3):
                submit(pad,study.items[qs[i]]['answer'],True)
                pad.locator('.positive').wait_for()
                if i<2:
                    click(pad,'下一项',True)
                    expect_text(pad,study.items[qs[i+1]]['prompt'])
            click(pad,'退出',True)
            click(p,'安排任务',True)
            p.locator('.arrangement .tabs button').nth(1).tap()
            expect(p.locator('.arrangement .pick select').nth(1)).to_have_value(study.bycode['ma0901'])
            p.locator('.arrangement input[type=text]').fill('先想一想余数和盒子')
            p.locator('.arrangement summary').tap()
            expect(p.locator('.outline li')).to_have_count(5)
            picture(p,screens,'安排任务-手机')
            p.locator('.arrangement .primary').tap()
            expect_text(p,'3 / 5 项已完成')
            assert_width(p)
            pad.goto(url+'#today')
            pad.reload()
            expect(pad.locator('.quest').first).to_contain_text('家长布置')
            expect(pad.locator('.quest').first).to_contain_text('3 / 5')
            picture(pad,screens,'任务合并-平板')
            click(pad,'继续学习',True)
            expect_text(pad,study.items[qs[3]]['prompt'])
            for i in (3,4):
                submit(pad,study.items[qs[i]]['answer'],True)
                pad.locator('.positive').wait_for()
                if i==3:
                    click(pad,'下一项',True)
                    expect_text(pad,study.items[qs[4]]['prompt'])
            click(pad,'看看收获')
            expect_text(pad,'这一关完成啦')
            print(kind,'自选预习、自由选课、家长 3/5 合并通过',flush=True)
            click(p,'学习简报',True)
            p.locator('.subject-report').first.wait_for()
            assert stats(p)==['5','7','4','1'],stats(p)
            picture(p,screens,'三科简报-手机')
            click(p,'按周',True)
            p.locator('.week-chart').wait_for()
            expect(p.locator('.stat-grid strong')).to_have_count(8)
            assert stats(p)==['5','7','4','0','1','0','1','0'],stats(p)
            picture(p,screens,'周报-手机')
            assert_width(p)
            p.locator('.subject-report.m').tap()
            p.locator('.record-row .warm').first.tap()
            expect(p.locator('.history li')).to_have_count(5)
            expect_text(p,'2 盒，剩 6 个')
            expect_text(p,'4 盒，剩 0 个')
            expect_text(p,'3 盒用掉 12 个')
            assert_width(p)
            picture(p,screens,'逐次答案-手机')
            click(p,'明天练一道同类题',True)
            click(p,'查看明天任务',True)
            expect_text(p,'同类新题')
            expect_text(p,'0 / 1 项已完成')
            print(kind,'周报、逐次答案和同类新题通过',flush=True)
            pad.goto(url+'#lesson/'+study.bycode['ca0302'])
            click(pad,'课前预习',True)
            sound(pad)
            assert check_db(tmp,"SELECT COUNT(*) FROM work WHERE result='speak'")==0
            pad.locator('.practice-check input').check()
            click(pad,'完成这一项',True)
            expect_text(pad,'完成啦')
            click(p,'学习简报',True)
            p.locator('.subject-report.c').tap()
            p.locator('.record-row').first.tap()
            click(p,'读得不错',True)
            expect_text(p,'抽查已记录')
            assert_width(p)
            picture(p,screens,'当面抽查-手机')
            click(p,'学习简报',True)
            expect_text(p,'抽查 1 项')
            assert stats(p)==['5','7','4','1']
            assert check_db(tmp,"SELECT COUNT(*) FROM checks WHERE verdict='pass'")==1
            now[0]+=timedelta(days=1)
            pad.goto(url+'#today')
            pad.reload()
            expect(pad.locator('.quest').first).to_contain_text('同类新题')
            entry(pad,0,True)
            prompt=pad.locator('.question h1').inner_text()
            assert prompt!=study.items[qs[0]]['prompt']
            assigned=check_db(tmp,"SELECT items FROM tasks WHERE day='2026-12-28' AND source='parent'")
            item=study.items[json.loads(assigned)[0]]
            assert prompt==item['prompt']
            submit(pad,item['answer'],True)
            expect_text(pad,'答对啦')
            p.reload()
            p.locator('.subject-report').first.wait_for()
            click(p,'按周')
            p.locator('.week-chart').wait_for()
            assert stats(p)==['1','1','1','0','0','0','0','1'],stats(p)
            p.get_by_role('button',name='上一周').tap()
            expect_text(p,'12月21日 – 12月27日')
            assert stats(p)==['5','7','4','0','1','0','1','0'],stats(p)
            click(p,'安排任务',True)
            p.locator('.arrangement summary').tap()
            click(p,'只选跟读',True)
            expect(p.locator('.outline input:checked')).to_have_count(1)
            p.locator('.arrangement .primary').tap()
            expect_text(p,'已安排 12月28日')
            expect(p.locator('.planned.c')).to_contain_text('0 / 1 项已完成')
            with study.store.connect() as c:
                one_task=next(t for t in study.scheduled(c,study.today(),True) if t['lesson'].startswith('c'))
                assert len(one_task['items'])==1 and study.items[one_task['items'][0]]['kind']=='speak'
            p.locator('.planned.c .delete').first.tap()
            click(p,'确认取消',True)
            expect(p.locator('.planned.c')).to_have_count(0)
            assert not errors,errors
            assert not no_external,no_external
            print(kind,'抽查单列，周一回访，历史周报通过',flush=True)
        except Exception:
            for page,caption in [(p,'phone'),(pc,'pc'),(pad,'pad')]:
                print(caption,page.url,page.locator('body').inner_text()[:210],flush=True)
                picture(page,screens,'debug-'+caption)
            print(errors)
            raise
        finally:b.close()

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--engine',default='chromium')
    a.add_argument('--screens',type=Path)
    args=a.parse_args()
    flow(args.engine,args.screens)

