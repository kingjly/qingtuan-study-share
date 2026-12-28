"""Camera file flow and AI controls in a real browser. Local synthetic responses only."""
import uuid,io,sys,tempfile,json
from unittest.mock import patch
from browser_flow import serve,sync_playwright,expect,assert_width,ROOT,click
from browser_family import unlock
from PIL import Image,ImageDraw
from pathlib import Path

def exercise(engine):
    calls=[]
    def mock(token,model,prompt,image,budget):
        calls.append(model)
        if '六位数字' in prompt:return ('562721' if image else prompt[-6:]),6
        if image:return '{"rows":[{"num":"1","prompt":"37＋26 =","read":"53"}]}',80
        if '换情境' in prompt:return '{"rows":[{"num":"1","kind":"number","prompt":"3×6 =","answer":"18","why":"三六十八","tag":"3 的乘法"}]}',80
        return '{"tip":"想一想，先算哪一位？"}',15
    im=Image.new('RGB',(780,400),'white')
    ImageDraw.Draw(im).text((55,130),'1.   37 + 26 = 53',font_size=54,fill='black')
    buf=io.BytesIO()
    im.save(buf,'JPEG')
    raw=buf.getvalue()
    folder=ROOT/'.work'/'tutor-browser'/engine
    folder.mkdir(exist_ok=True,parents=True)
    with patch('school.router.transport',mock),patch('school.router.challenge',lambda:('562721',raw)),tempfile.TemporaryDirectory() as tmp,serve(tmp) as (url,s),sync_playwright() as pw:
        browser=getattr(pw,engine).launch()
        errors=[]
        def page(w,h):
            p=browser.new_page(viewport=dict(width=w,height=h),locale='zh-CN',is_mobile=engine!='firefox' and w<1000,has_touch=True)
            p.set_default_timeout(8500)
            p.on('pageerror',lambda message:errors.append(str(message)))
            p.on('response',lambda r:errors.append(str(r.status)+' '+r.url) if r.status>=400 else None)
            def guard(r):
                if r.request.url.startswith((url,"blob:"+url)):r.continue_()
                else:errors.append(r.request.url[:90]);r.abort()
            p.route('**/*',guard)
            return p
        pc=page(1260,900)
        phone=page(360,780)
        def shot(p,key):
            p.wait_for_timeout(180)
            p.screenshot(path=folder/(key+'.png'),full_page=True)
            assert_width(p)
        try:
            with s.store.connect(write=True) as c:
                for sub in 'cme':s.set_position(c,sub,s.ordered[sub][-1])
            unlock(pc,url,first=True)
            pc.goto(url+'#parent/ai/config')
            token=uuid.uuid4().hex
            pc.locator('.ai-fieldbar input[type="password"]').fill(token)
            click(pc,'测试并保存')
            pc.get_by_text('密钥已加密保存',exact=True).wait_for()
            assert token not in json.dumps(pc.context.storage_state())
            for x in pc.locator('.ai-switch input').all():x.check()
            click(pc,'保存权限与上限')
            pc.get_by_text('文字辅导已开启',exact=False).first.wait_for()
            shot(pc,'settings')
            phone.goto(url+'#coach')
            phone.get_by_label('从文件选择照片').set_input_files(dict(name='demo.jpg',mimeType='image/jpeg',buffer=raw))
            c=phone.locator('.photo-pad canvas')
            c.wait_for()
            click(phone,'旋转')
            click(phone,'撤销')
            expect(c).to_have_attribute('width','780')
            c.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
            phone.wait_for_timeout(350)
            b=c.bounding_box()
            phone.mouse.move(b['x']+10,b['y']+13)
            phone.mouse.down()
            phone.mouse.move(b['x']+72,b['y']+26,steps=3)
            phone.mouse.up()
            click(phone,'确认遮住')
            shot(phone,'camera')
            click(phone,'交给家长看看')
            phone.get_by_text('撤回',exact=True).wait_for()
            assert len(calls)==4
            pc.goto(url+'#parent/ai')
            click(pc,'刷新')
            pc.get_by_text('手写作业',exact=False).first.click()
            pc.get_by_placeholder('逐小题数，最多 50 题').fill('1')
            pc.locator('.ai-switch input').first.check()
            shot(pc,'consent')
            click(pc,'确认发送本页')
            pc.get_by_text('逐题核对',exact=True).wait_for()
            shot(pc,'review')
            click(pc,'再练')
            for box in pc.locator('.ai-editor .ai-switch input,.ai-column .ai-switch input').all():box.check()
            click(pc,'确认判定')
            pc.get_by_text('更正判定',exact=True).wait_for()
            phone.goto(url+'#mistakes')
            phone.locator('.catalog-toolbar').wait_for()
            phone.goto(url+'#coach')
            click(phone,'给我提示')
            phone.get_by_text('想一想，先算哪一位？',exact=False).wait_for()
            shot(phone,'help')
            phone.get_by_label('我再试试').fill('63')
            click(phone,'核对订正')
            phone.get_by_text('这次记为订正',exact=False).wait_for()
            pc.goto(url+'#parent/ai/new')
            pc.get_by_label('已学课次').select_option(s.bycode['ma0901'])
            pc.get_by_label('选题范围').select_option('topic')
            pc.get_by_label('训练方向').select_option('times')
            pc.get_by_label('题量').select_option('1')
            click(pc,'请 DeepSeek 出新题')
            pc.get_by_text('预览与编辑',exact=True).wait_for()
            pc.locator('.ai-switch input').last.check()
            shot(pc,'editor')
            click(pc,'发布练习')
            pc.get_by_text('已布置 · ',exact=False).first.wait_for()
            pc.set_viewport_size(dict(width=360,height=780))
            pc.goto(url+'#parent/ai/config')
            pc.get_by_text('密钥已加密保存',exact=True).wait_for()
            shot(pc,'narrow')
            assert not errors,errors
            print('PASS',engine,len(calls),'synthetic requests')
        except Exception:
            print('ERRORS',errors,flush=True)
            for name,p in [('pc',pc),('phone',phone)]:
                p.screenshot(path=folder/('fail-'+name+'.png'),full_page=True)
                print(name,p.url,p.locator('body').inner_text()[-330:],flush=True)
            raise
        finally:browser.close()
if __name__=='__main__':exercise(sys.argv[1] if len(sys.argv)>1 else 'chromium')

