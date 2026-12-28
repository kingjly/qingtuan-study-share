"""Phone/tablet acceptance using a disposable store, generated microphone and fake cloud."""
from __future__ import annotations
import argparse,tempfile
from pathlib import Path
from unittest.mock import patch
from browser_flow import serve,sync_playwright,expect,assert_width,ROOT
from browser_touch141 import touch_drag
from school.storage import compact,set_value
from school.router import FLASH,MIMO


def run(engine,out,wide=False):
    seen=[]
    problems=[]
    def provider(token,model,prompt,raw,budget):
        assert token=='demo-only'
        seen.append((model,bool(raw)))
        if model==MIMO:return '{"text":"六十三","clear":true}',3
        if raw:return '{"text":"63","clear":true}',3
        return '{"reply":"一起找找题目里的条件，先看什么？"}',5

    with (tempfile.TemporaryDirectory(prefix='companion-ui-') as tmp,
          patch('school.router.transport',provider),
          patch('school.router.unlock',return_value='demo-only'),
          patch('school.media_ai._speech',return_value=(ROOT/'docs/evidence/chinese.mp3').read_bytes()),
          serve(tmp) as (url,s),sync_playwright() as pw):
        (Path(tmp)/'opendesign.dpapi').write_bytes(b'inert')
        with s.store.connect(True,True) as c:
            set_value(c,'tutor.settings',compact(dict(enabled=True,photos=False,limit=25,
                caps={FLASH:dict(text=True,image=True)},handwriting=True,dialogue=True,speak=True,transcribe=True)))
        b=getattr(pw,engine).launch()
        ctx=b.new_context(viewport=dict(width=1024 if wide else 390,height=768 if wide else 844),
                          has_touch=True,is_mobile=engine!='firefox',locale='zh-CN',service_workers='block')
        def route(r):
            if r.request.url.startswith((url,'data:','blob:')):r.continue_()
            else:problems.append('unexpected outgoing request');r.abort()
        ctx.route('**/*',route)
        p=ctx.new_page()
        p.set_default_timeout(8500)
        p.on('pageerror',lambda e:problems.append(str(e)))
        p.on('response',lambda r:problems.append((r.status,r.url)) if r.status>=400 else None)
        def btn(t):return p.get_by_role('button',name=t,exact=True).first
        def tap(t):btn(t).tap()
        def shot(name):
            assert_width(p)
            if out:
                out.mkdir(parents=True,exist_ok=True)
                p.screenshot(path=out/(engine+('-tablet-' if wide else '-phone-')+name+'.png'),full_page=True,animations='disabled')
        try:
            # This Web Audio source simulates the device. No microphone or household audio.
            p.add_init_script("""(()=>{
             Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>{
              window.invoked=(window.invoked||0)+1; if(window.deny)throw new Error('denied')
              const a=new AudioContext(),d=a.createMediaStreamDestination(),o=a.createOscillator()
              o.connect(d)
              o.frequency.setValueAtTime(220,a.currentTime)
              o.frequency.linearRampToValueAtTime(540,a.currentTime+1.2)
              o.start();o.stop(a.currentTime+1.4)
              o.onended=()=>a.close()
              await a.resume()
              return d.stream
             }}})
            })()""")
            p.goto(url)
            p.locator('.qt-launch').wait_for()
            shot('home')
            p.locator('.qt-launch').tap()
            p.locator('.tb-search input').fill('淹没')
            expect(p.locator('.tb-contents')).to_contain_text('mò')
            shot('dictionary')
            tap('数学动手屋')
            p.locator('.tb-array').wait_for()
            shot('math')
            tap('英语随身查')
            expect(p.locator('.tb-contents')).to_contain_text('pumpkin')
            shot('english')
            lesson=next(l for l,v in s.lessons.items() if l.startswith('m') and v['stages']['practice'] and s.items[v['stages']['practice'][0]]['kind']=='number')
            p.goto(url+'#lesson/'+lesson)
            p.locator('.path > button').nth(2).tap()
            p.locator('.question h1').wait_for()
            shot('exercise')
            tap('写或说')
            canvas=p.locator('.qt-canvas canvas')
            if engine=='chromium':touch_drag(p,canvas,[(.2,.3),(.55,.3),(.4,.85)])
            else:
                canvas.tap()
                canvas.tap(position={'x':85,'y':42})
            tap('识别笔迹')
            assert seen==[]
            tap('确认发送笔迹')
            input_box=p.locator('.qt-field input')
            expect(input_box).to_have_value('63')
            input_box.fill('六十三或者六十四')
            tap('63')
            tap('填到题目里')
            expect(p.locator('.number-entry input')).to_have_value('63')
            shot('ink')
            if engine=='chromium':
                mic=btn('按住说话')
                def press(cancel=False):
                    mic.scroll_into_view_if_needed()
                    pos=mic.bounding_box()
                    p.mouse.move(pos['x']+30,pos['y']+22)
                    p.mouse.down()
                    p.wait_for_timeout(820)
                    if cancel:p.mouse.move(0,0)
                    p.mouse.up()
                press(True)
                expect(p.locator('.qt-clip')).to_have_count(0)
                assert len(seen)==1
                p.evaluate('window.deny=true')
                press()
                expect(p.locator('.qt-mic')).to_contain_text('没能打开')
                p.evaluate('window.deny=false')
                press()
                assert p.evaluate('window.invoked')==3
                expect(p.locator('.qt-clip audio')).to_be_visible()
                assert len(seen)==1
                shot('mic')
                tap('确认发送录音转文字')
                expect(input_box).to_have_value('六十三')
            tap('随手查')
            p.locator('.qt-fold:visible input').fill('没有')
            tap('查一查')
            tap('先自己想')
            expect(p.locator('.feedback')).to_have_count(0)
            tap('写或说')
            expect(p.locator('.qt-canvas canvas')).to_be_visible()
            expect(btn('撤销')).to_be_enabled()
            tap('问青团')
            p.locator('.qt-talk textarea').fill('我该先看哪里？')
            tap('确认提问')
            expect(p.locator('.qt-say')).to_contain_text('一起找找')
            expect(p.locator('.number-entry input')).to_have_value('63')
            tap('发送这句云端朗读')
            if engine=='webkit':
                # iOS/WebKit may require a direct user gesture after the cloud response.
                p.wait_for_timeout(300)
                if not btn('停止播放').is_visible():
                    assert not btn('发送这句云端朗读').is_visible()
                    tap('再听一遍')
            tap('停止播放')
            p.locator('.qt-talk textarea').tap()
            p.keyboard.insert_text('接下来呢？')
            expect(p.locator('.qt-talk textarea')).to_have_value('接下来呢？')
            tap('确认追问')
            expect(p.locator('.qt-talk details')).to_be_attached()
            shot('dialogue')
            p.goto(url+'#review/ca')
            tap('独立小测 · 交卷再看答案')
            p.locator('.qt-quiz').wait_for()
            assert not btn('问青团').count()
            shot('quiz')
            p.reload()
            tap('继续学习')
            p.locator('.qt-quiz').wait_for()
            tap('放弃小测');tap('确认放弃')
            p.locator('.qt-launch').wait_for()
            p.goto(url+'#review/ma')
            tap('独立小测 · 交卷再看答案')
            p.locator('.qt-quiz').wait_for()
            from school.companion import active
            with s.store.connect() as c:
                plan=active(s,c)['plan']
            for key in plan['items']:
                q=s.items[key]
                expect(p.locator('.question h1')).to_have_text(q['prompt'])
                if q['kind']=='number':p.locator('.number-entry input').fill(q['answer'])
                elif q['kind']=='parts':
                    from browser_flow import solve_parts
                    solve_parts(p,q)
                elif q['kind']=='order':
                    for opt in q['answer'].split(' → '):
                        next(v for v in p.locator('.sorting button').all() if v.get_attribute('data-value')==opt).tap()
                else:next(v for v in p.locator('.choices button.option').all() if v.get_attribute('data-value')==q['answer']).tap()
                tap('保存这一题')
            tap('确认交卷')
            expect(p.locator('.qt-exam-summary article')).to_have_count(len(plan['items']))
            shot('submitted')
            tap('回到今天')
            p.locator('.qt-launch').wait_for()
            assert not problems,problems
            print('PASS',engine,'tablet' if wide else 'phone',len(seen),'simulated model requests')
        except BaseException:
            print(p.url,problems,p.locator('body').inner_text()[-430:])
            shot('failure')
            raise
        finally:b.close()

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--engine',default='chromium')
    arg.add_argument('--tablet',action='store_true')
    arg.add_argument('--out',type=Path,default=ROOT/'.work/companion-screens')
    a=arg.parse_args()
    run(a.engine,a.out,a.tablet)

