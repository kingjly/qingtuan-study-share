"""Open the local help file without a running server or outside connection."""
from browser_flow import *
from html.parser import HTMLParser
import re

class Links(HTMLParser):
    def __init__(self,folder):
        super().__init__()
        self.folder=folder
    def handle_starttag(self,name,attrs):
        if name not in ('a','img','source'):return
        values=dict(attrs)
        ref=values.get('href' if name=='a' else 'src','')
        assert ref
        if name=='img':assert ref.startswith('data:image/')
        if name=='source':
            if ref.startswith('data:'):
                assert ref.startswith('data:audio/mpeg;base64,')
                import base64
                self.embedded=base64.b64decode(ref.split(',',1)[1])
            else:
                assert ref in ('docs/evidence/chinese.mp3','docs/evidence/math.mp3','docs/evidence/english.mp3')
                assert (self.folder / ref).read_bytes()==self.embedded
            return
        if not ref.startswith(('https:','http://127.0.0.1:17652/','data:','#')):
            assert (self.folder/ref).is_file(),ref

def run(root,screens=None,engine_name='chromium',check_links_only=False):
    local=(root/'家庭使用指南.html').resolve()
    Links(root).feed(local.read_text('utf8'))
    errors=[];outside=[]
    with sync_playwright() as pw:
        engine=getattr(pw,engine_name)
        b=engine.launch(executable_path=engine.executable_path)
        ctx=b.new_context(viewport={'width':1300,'height':860},locale='zh-CN')
        p=ctx.new_page()
        p.on('pageerror',lambda e:errors.append(str(e)))
        def local_only(r):
            # WebKit exposes native controls' in-memory assets as opaque local blob URLs.
            if r.request.url.startswith(('file:','data:','blob:null/')):r.continue_()
            else:outside.append(r.request.url);r.abort()
        p.route('**/*',local_only)
        p.goto(local.as_uri())
        p.wait_for_load_state()
        assert p.locator('section').count()==13
        assert p.locator('figure').count()==15
        assert p.locator('#tutor figure').count()==6
        assert p.locator('#training figure').count()==3
        assert p.evaluate("()=>Array.from(document.images).every(e=>e.complete&&e.naturalWidth>0)")
        assert_width(p)
        if screens:
            screens.mkdir(exist_ok=True,parents=True)
            p.screenshot(path=screens/'指南-电脑.png')
        p.locator('#everyday .zoom').click()
        expect(p.locator('dialog')).to_be_visible()
        expect(p.locator('dialog img')).to_be_visible()
        p.keyboard.press('Escape')
        expect(p.locator('dialog')).not_to_be_visible()
        p.locator('a[href="#samples"]').click()
        clips=p.locator('#samples audio')
        expect(clips).to_have_count(3)
        expect(p.locator('audio source[src^="data:"]')).to_have_count(3)
        p.locator('#samples summary').click()
        files=p.locator('#samples details a')
        expect(files).to_have_count(3)
        for element in files.all():
            expect(element).to_be_visible()
            assert (root / element.get_attribute('href')).read_bytes().startswith(b'\xff')
        p.locator('#samples summary').click()
        if not check_links_only:
            p.wait_for_function("Array.from(document.querySelectorAll('#samples audio')).every(a=>a.duration>1&&a.duration<10)",timeout=8500)
            if screens:p.screenshot(path=screens/'指南-试听.png')
            for index in (1,0,2):
                clips.nth(index).evaluate('a=>a.play()')
                expect(clips.nth(index)).to_have_js_property('paused',False)
                assert clips.evaluate_all('all=>all.filter(a=>!a.paused).length')==1
            expect(clips.nth(2)).to_have_js_property('ended',True,timeout=8000)
        p.locator('a.action').click()
        rows=p.locator('#index tbody tr:visible')
        expect(rows).to_have_count(212)
        p.locator('#book').select_option('英语二上')
        expect(rows).to_have_count(20)
        p.locator('#search').fill('autumn')
        expect(rows.first).to_contain_text("Unit 4 Autumn")
        p.locator('#search').fill('没有这个词')
        expect_text(p,'没找到这课')
        p.locator('#clear').click()
        expect(rows).to_have_count(212)
        for w in (320,360,768,1024):
            p.set_viewport_size(dict(width=w,height=740))
            assert_width(p)
            assert p.evaluate("()=>Array.from(document.querySelectorAll('.track audio')).every(a=>a.getBoundingClientRect().right<=innerWidth)")
        p.set_viewport_size(dict(width=360,height=800))
        p.locator('#verify .zoom').click()
        expect(p.locator('dialog img')).to_be_visible()
        assert_width(p)
        click(p,'关闭大图')
        expect(p.locator('dialog')).not_to_be_visible()
        if screens:
            p.locator('#samples').evaluate("s=>s.scrollIntoView()")
            p.screenshot(path=screens/'指南-手机试听.png')
        p.locator('#book').select_option('数学二上')
        p.locator('#search').fill('余数')
        expect(rows.first).to_contain_text('余数')
        p.locator('#index').scroll_into_view_if_needed()
        assert_width(p)
        if screens:p.screenshot(path=screens/'指南-查课.png')
        assert not outside and not errors,(outside,errors)
        print('家庭使用指南、插图、备用文件、离线筛选和多屏浏览通过。', '未验证内嵌播放' if check_links_only else '三科试听通过')
        b.close()
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--root',type=Path,default=ROOT)
    a.add_argument('--screens',type=Path)
    a.add_argument('--engine',dest='engine_name',choices=('chromium','webkit','firefox'),default='chromium')
    a.add_argument('--check-links-only',action='store_true',help='音频部分仅检查备用文件，不验证内嵌播放')
    run(**vars(a.parse_args()))

