"""Full parent → child → parent route checks using only a temporary local host."""
import json, tempfile, sys
from unittest.mock import patch
from pathlib import Path
from browser_flow import serve, sync_playwright, expect, click, assert_width, ROOT
from browser_family import unlock
from school.storage import compact,set_value
from school.router import FLASH
from school.learning import uid
from school.tutor import create, Item

def exercise(engine):
    dest=ROOT/'.work'/'links141'/engine
    dest.mkdir(exist_ok=True,parents=True)
    calls=[]
    def fake(*args):
        calls.append('request')
        return '{"tip":"看一看个位，满十要怎么办？"}',15
    with tempfile.TemporaryDirectory() as tmp, patch('school.router.unlock',return_value='test-only'),patch('school.router.transport',fake),serve(tmp) as (url,s),sync_playwright() as pw:
        (Path(tmp)/'opendesign.dpapi').write_bytes(b'test-only')
        with s.store.connect(True,True) as db:
            set_value(db,'tutor.settings',compact(dict(enabled=True,limit=30,caps={FLASH:dict(text=True)})))
        with s.store.connect(write=True) as c:
            for sub,code in [('m','ma0901'),('e','ea0401'),('c','ca0801')]:
                s.set_position(c,sub,s.bycode[code])
            word=Item(num='1',prompt='换个词说说“开心”。',answer='高兴',read='难过',review='错',why='看词义。',tag='近义词').model_dump()
            word.update(confirmedAt=s.now(),due=s.today())
            doc=create(c,s,uid('link-test'),'photo','reviewed','local',dict(lesson=s.bycode['ca0101'],topic='phrase',
                title='我的语文作业',items=[word],expected=1,numbers=['1']))
        browser=getattr(pw,engine).launch()
        errors=[]
        def new(size):
            p=browser.new_page(viewport=dict(width=size,height=860),has_touch=True,is_mobile=engine!='firefox' and size<900,locale='zh-CN')
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('response',lambda r:errors.append((r.status,r.url)) if r.status>=400 else None)
            def guard(r):
                if r.request.url.startswith(url):r.continue_()
                else:errors.append('outside');r.abort()
            p.route('**/*',guard);p.set_default_timeout(7500)
            return p
        def shot(p,f):
            p.wait_for_timeout(150)
            p.screenshot(path=dest/(f+'.png'),full_page=True)
            assert_width(p)
        pc=new(1250)
        phone=new(360)
        try:
            unlock(pc,url,first=True)
            pc.goto(url+'#parent/tasks/'+s.today()+'/m')
            click(pc,'明天')
            pc.locator('.ai-parent-link').click()
            pc.locator('.coach-supply').wait_for()
            date=pc.get_by_label('安排日期').input_value()
            assert date>s.today()
            expect(pc.get_by_label('已学课次')).to_have_value(s.bycode['ma0901'])
            shot(pc,'lesson')
            pc.goto(url+'#parent/training/m/times/'+s.today())
            click(pc,'补因数');click(pc,'6');click(pc,'7')
            click(pc,'用这个范围智能出题 →')
            pc.locator('.coach-supply').wait_for()
            expect(pc.get_by_label('练习方式')).to_have_value('补因数')
            expect(pc.get_by_label('已学册次')).to_have_value('ma')
            expect(pc.locator('.coach-scope')).to_contain_text('6、7 的口诀')
            expect(pc.locator('.coach-scope')).not_to_contain_text('有余数')
            assert pc.locator('.ai-tools button[aria-pressed="true"]').all_text_contents()==['6','7']
            pc.set_viewport_size(dict(width=360,height=820))
            shot(pc,'times')
            click(pc,'从本地题库选题')
            pc.get_by_text('预览与编辑',exact=True).wait_for()
            pc.locator('.ai-switch input').last.check()
            click(pc,'发布练习')
            click(pc,'查看安排')
            click(pc,'回看题目和依据')
            pc.get_by_text('已布置 · ',exact=False).first.wait_for()
            pc.goto(url+'#parent/ai/new/lesson/'+s.bycode['ea0401'])
            pc.locator('.coach-supply').wait_for()
            pc.get_by_label('训练方向').select_option('listen')
            pc.get_by_text('这种练法需要',exact=False).first.wait_for()
            expect(pc.get_by_role('button',name='请 DeepSeek 出新题')).to_be_disabled()
            click(pc,'从本地题库选题')
            pc.locator('.coach-original-card').first.wait_for()
            shot(pc,'audio')
            phone.goto(url+'#mistakes')
            phone.get_by_label('我再试试').fill('快乐')
            click(phone,'核对订正')
            click(phone,'意思一样吗？请家长看看')
            phone.get_by_text('已请家长看看',exact=False).wait_for()
            shot(phone,'recheck')
            pc.goto(url+'#parent/ai')
            pc.get_by_text('订正待确认',exact=True).first.wait_for()
            pc.get_by_text('我的语文作业',exact=True).click()
            shot(pc,'approve')
            click(pc,'订正通过')
            pc.get_by_text('· 已订正',exact=False).first.wait_for()
            click(pc,'只练这个难点 →')
            pc.locator('.coach-basis').wait_for()
            expect(pc.get_by_label('训练方向')).to_have_value('phrase')
            pc.set_viewport_size(dict(width=1250,height=860))
            shot(pc,'source')
            phone.goto(url+'#coach')
            phone.get_by_text('我的作业夹',exact=True).wait_for()
            phone.goto(url+'#mistakes')
            phone.get_by_label('也看已巩固').check()
            phone.get_by_text('已订正 · ',exact=False).first.wait_for()
            with s.store.connect(write=True) as c:
                math=Item(num='3',prompt='6 × 7 =',answer='42',read='48',review='错',why='六七四十二。',tag='乘法').model_dump()
                math.update(confirmedAt=s.now(),due=s.today())
                prior=create(c,s,uid('link-math'),'photo','reviewed','local',dict(lesson='',topic='',
                    title='数学练习纸',items=[math],expected=1,numbers=['3']))
            pc.goto(url+'#parent/ai/doc/'+prior['id'])
            click(pc,'只练这个难点 →')
            pc.locator('.coach-supply').wait_for()
            expect(pc.get_by_label('已学册次')).to_have_value('ma')
            expect(pc.get_by_label('练习方式')).to_have_value('口诀求积')
            assert pc.locator('.ai-tools button[aria-pressed="true"]').all_text_contents()==['7']
            shot(pc,'target')
            assert not calls and not errors,(calls,errors)
            print('PASS',engine,'lesson and day, specialty and tables, source material, parent correction, no cloud calls')
        except Exception:
            print('ERRORS',errors)
            for key,p in [('pc',pc),('phone',phone)]:
                print(key,p.url,p.locator('body').inner_text()[-400:])
                p.screenshot(path=dest/('failure-'+key+'.png'),full_page=True)
            raise
        finally:browser.close()
if __name__=='__main__':exercise(sys.argv[1] if len(sys.argv)>1 else 'chromium')

