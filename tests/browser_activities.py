"""Exercise manipulative aids, writing and audio controls on a disposable, fully offline profile."""
from __future__ import annotations
from browser_flow import *
from playwright.sync_api import expect

def play(kind='chromium',screens=None,lower=False):
    with tempfile.TemporaryDirectory(prefix='青团 动手 ') as tmp, sync_playwright() as pw, serve(tmp) as (url,study):
        engine=getattr(pw,kind)
        b=engine.launch(executable_path=engine.executable_path)
        ctx=b.new_context(viewport={'width':360,'height':800},has_touch=True,is_mobile=kind!='firefox',locale='zh-CN')
        outside=[]
        errors=[]
        bad=[]
        def block(route):
            if not route.request.url.startswith(url):
                outside.append(route.request.url)
                route.abort()
            else:route.continue_()
        ctx.route('**/*',block)
        p=ctx.new_page()
        p.set_default_timeout(5000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('response',lambda r:bad.append((r.url,r.status)) if r.status>=400 else None)
        p.goto(url)
        p.locator('.quest').first.wait_for()

        def start(code,stage,j=0):
            lesson=study.bycode[code]
            item=study.lessons[lesson]['stages'][stage][j]
            # Prefix already finished, as if the learner had paused on another device.
            if j:
                with study.store.connect(write=True) as c:
                    a=study.study(c,lesson=lesson,stage=stage)
                    for q in a['questions'][:j]:
                        if q['result']:continue
                        correct=study.items[q['id']].get('answer')
                        study.event(c,work=q['work'],id=q['work']+'ok',revision=q['revision'],
                            how='try' if correct else 'finish',answer=correct or '')
            p.goto(url+'#lesson/'+lesson)
            target=p.locator('.path > button').nth(['preview','review','practice','extend'].index(stage))
            target.tap()
            expect(p.locator('.question h1')).to_have_text(study.items[item]['prompt'])
            assert_width(p)
            return study.items[item]
        def complete():
            p.locator('.practice-check input').check()
            click(p,'完成这一项',True)
            p.locator('.feedback').wait_for()
            assert_width(p)
        start('ca0101','practice',5)
        p.locator('.tian svg path').first.wait_for(state='attached')
        p.locator('.choose-char').nth(1).tap()
        p.wait_for_function("()=>document.querySelectorAll('.tian:first-child svg path').length>2")
        assert p.locator('.tian svg').first.get_attribute('viewBox')=='0 0 200 200'
        p.locator('.writing .soft').first.tap()
        expect_text(p,'演示中')
        trace=p.locator('.tian svg').last.bounding_box()
        x,y,w,h=[trace[k] for k in ('x','y','width','height')]
        if kind=='firefox':
            # A touch-enabled Firefox context delivers touch pointer events, but not mouse pointers.
            p.touchscreen.tap(x+w*.34,y+h*.3)
        else:
            p.mouse.move(x+w*.34,y+h*.3)
            p.mouse.down()
            p.mouse.move(x+w*.76,y+h*.3,steps=6)
            p.mouse.up()
        expect(p.locator('.tian svg').last.locator(':scope > path')).to_have_count(1)
        click(p,'撤一笔')
        expect(p.locator('.tian svg').last.locator(':scope > path')).to_have_count(0)
        p.locator('.choose-char').nth(2).tap()
        p.locator('.tian').first.locator('svg path').first.wait_for(state='attached')
        picture(p,screens,'描红-手机')
        complete()
        print(kind,'笔顺、描红及撤销通过',flush=True)
        click(p,'下一项',True)
        p.locator('.dictation').wait_for()
        assert p.locator('.dictation strong').count()==0
        sound(p)
        click(p,'写好后核对',True)
        expect(p.locator('.dictation strong')).to_have_count(1)
        picture(p,screens,'听写-手机')
        click(p,'藏起来',True)
        expect(p.locator('.dictation strong')).to_have_count(0)
        complete()
        q=start('ca0102','review',1)
        assert q['hintArt']['type']=='startHanzi'
        click(p,'给我提示',True)
        expect(p.locator('.read-question audio')).to_have_count(1)
        expect(p.locator('.feedback audio')).to_have_count(0)
        click(p,'看示范',True)
        p.locator('.stroke-clue path').first.wait_for(state='attached')
        first=p.locator('.stroke-clue path').count()
        assert 0<first<len(json.loads((ROOT/'client/public/strokes'/(str(ord(q['answer']))+'.json')).read_text('utf8'))['strokes'])
        sound(p.locator('.feedback'))
        picture(p,screens,'起笔提示-手机')
        submit(p,q['answer'],True)
        expect(p.locator('.big-char')).to_have_text(q['answer'])
        print(kind,'听写自查、起笔提示、听词和范字通过',flush=True)
        q=start('ca0101','review',2)
        assert q['kind']=='order'
        for v in q['answer'].split(' → '):click(p,v,True)
        picture(p,screens,'排序-手机')
        click(p,'确定',True)
        p.locator('.positive').wait_for()
        q=start('ma0603','review')
        picture(p,screens,'算盘-手机')
        p.locator('input[inputmode=numeric]').fill(q['answer'])
        p.locator('input[inputmode=numeric]').press("Enter")
        p.locator('.positive').wait_for()
        q=start('ma0901','review')
        for name in ('给我提示','看示范','看讲解'):click(p,name,True)
        expect_text(p,'3 盒用掉 12 个')
        complete()
        p.goto(url+'#mistakes')
        # Asking for hints without a wrong answer is not an incorrect attempt.
        expect_text(p,'这儿还没有错题')
        q=start('ma0901','review',1)
        submit(p,next(o for o in q['options'] if o!=q['answer']),True)
        p.locator('.feedback').wait_for()
        submit(p,q['answer'],True)
        expect_text(p,'这次做对啦')
        p.goto(url+'#mistakes')
        click(p,'换题再试',True)
        p.locator('.question').wait_for()
        assert p.locator('.question h1').inner_text()!=q['prompt']
        print(kind,'排序、数字提交、完整讲解、错题换题通过',flush=True)
        start('ma0302','extend')
        p.locator('.tile-row button').nth(1).tap()
        p.get_by_role('button',name='向右移').tap()
        click(p,'旋转',True)
        click(p,'翻面',True)
        assert 'rotate(45)' in p.locator('.playable polygon').last.get_attribute('transform')
        assert_width(p)
        picture(p,screens,'七巧板-手机')
        p.set_viewport_size({'width':768,'height':1024})
        click(p,'重来')
        orig=p.locator('.playable g').first.get_attribute('transform')
        box=p.locator('.playable text').first.bounding_box()
        if kind=='firefox':
            p.touchscreen.tap(box['x']+5,box['y']+6)
            p.get_by_role('button',name='向左移').tap()
        else:
            p.mouse.move(box['x']+5,box['y']+6)
            p.mouse.down()
            p.mouse.move(box['x']-84,box['y']+35,steps=8)
            p.mouse.up()
        assert p.locator('.playable g').last.locator('text').text_content()=='1'
        assert p.locator('.playable g').last.get_attribute('transform')!=orig
        picture(p,screens,'七巧板-竖平板')
        assert_width(p)
        complete()
        print(kind,'七巧板按钮、翻转和移动通过',flush=True)
        start('ea1101','preview',1)
        before=p.locator('.cardface b').first.inner_text()
        click(p,'下一张',True)
        assert p.locator('.cardface b').first.inner_text()!=before
        click(p,'看中文意思',True)
        click(p,'慢一点',True)
        sound(p)
        assert p.locator('audio').first.evaluate('a=>a.playbackRate')<1
        sound(p)
        click(p,'上一张',True)
        assert p.locator('.cardface b').first.inner_text()==before
        sound(p)
        picture(p,screens,'英语图解词卡')
        complete()
        print(kind,'英语翻卡、慢读、重播和换音频通过',flush=True)
        p.set_viewport_size({'width':360,'height':800})
        q=start('ea0401','review',5)
        assert 'voices' in q and not q.get('listen')
        expect(p.locator('.option-pair .audio-btn')).to_have_count(3)
        sound(p.locator('.option-pair').first)
        assert p.locator('.option[aria-pressed=true]').count()==0
        for option in p.locator('.option-pair').all():
            text=option.locator('.option').get_attribute('data-value')
            assert option.locator('audio').get_attribute('src')==q['voices'][text]
        picture(p,screens,'英文对话-手机')
        submit(p,q['answer'],True)
        p.locator('.positive').wait_for()
        assert_width(p)
        print(kind,'情境选择的英文试听和提交分开，音文对应通过',flush=True)
        if lower:
            p.set_viewport_size({'width':360,'height':800})
            q=start('cb0601','review',6)
            assert q['poem']
            click(p,'看拼音',True)
            expect(p.locator('.poem .verse small').first).to_be_visible()
            click(p,'试着背',True)
            assert '﹍' in p.locator('.show-line').first.inner_text()
            p.locator('.show-line').first.tap()
            assert q['audio'][0]['text'] in p.locator('.show-line').first.inner_text()
            sound(p)
            picture(p,screens,'背诗-手机')
            click(p,'打开原诗核对',True)
            complete()
            q=start('mb0401','review',5)
            expect(p.locator('.clockwork output')).to_have_text('7:00')
            for _ in range(6):click(p,'＋5 分',True)
            expect(p.locator('.clockwork output')).to_have_text('7:30')
            click(p,'＋1 时',True)
            click(p,'−5 分',True)
            expect(p.locator('.clockwork output')).to_have_text('8:25')
            picture(p,screens,'拨钟-手机')
            click(p,'拨回原位',True)
            expect(p.locator('.clockwork output')).to_have_text('7:00')
            complete()
            for code,stage,index in [('mb0101','review',1),('mb0102','review',2),('mb0301','review',0),('mb0402','review',1),('mb0403','review',0),('mb0601','review',0),('mb0602','review',0),('mb0603','review',3),('mb1001','review',0),('mb1002','review',0),('mb1003','review',3),('eb0101','review',0),('cb0801','practice',5)]:
                q=start(code,stage,index)
                if q.get('listen'):sound(p)
                if code=='mb0601':
                    p.locator('.tokens button').first.tap()
                    p.locator('.tokens button').last.tap()
                    expect_text(p,'已经标了 2 个')
                    click(p,'清除记号',True)
                    expect_text(p,'点图形做个记号')
                if code=='mb1001':
                    assert p.locator('.option .solid-shape').count()==3
                    for opt in p.locator('.option').all():assert opt.locator('svg').get_attribute('aria-label')==opt.get_attribute('data-value')
                picture(p,screens,code+'-手机')
                if q['kind']=='choice':submit(p,q['answer'],True)
                if q['kind']=='number':
                    p.locator('input[inputmode=numeric]').fill(q['answer'])
                    click(p,'确定')
                if q.get('answer'):p.locator('.positive').wait_for()
                else:complete()
                assert_width(p)
            print(kind,'下册跟读背诵、拨钟与分类、图形、听力和书写通过',flush=True)
        assert not outside and not bad and not errors,(outside,bad,errors)
        b.close()
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--engine',default='chromium')
    a.add_argument('--screens',type=Path)
    a.add_argument('--lower',action='store_true')
    options=a.parse_args()
    play(options.engine,options.screens,options.lower)

