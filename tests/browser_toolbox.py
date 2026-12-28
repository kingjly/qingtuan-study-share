"""Touch and keyboard smoke tests using only a fresh local family profile."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
import tempfile

from browser_flow import ROOT, assert_width, serve
from playwright.sync_api import expect, sync_playwright


def sweep_math(page):
    """Verify every ordered product and its inverse through the same input event as handwriting."""
    results = page.evaluate("""async () => {
      const query = s => document.querySelector(s)
      const tick = () => new Promise(resolve => requestAnimationFrame(() => resolve()))
      const phrases = new Set(), issues = []
      async function test(a, b, term, op, expected) {
        window.dispatchEvent(new CustomEvent('qt:tool-query', {detail: term}))
        for (let i=0; i<20; i++) {
          await tick()
          if (query('.tb-dots')?.getAttribute('aria-label')!==a+' 行，每行 '+b+' 个' ||
              !query('.tb-formula')?.textContent.includes(op)) continue
          if (!query('.tb-chanted')) query('.tb-array .tb-quiet').click()
          await tick()
          const chant=query('.tb-chanted strong')?.textContent
          if (query('.tb-formula').textContent!==expected || !chant) continue
          phrases.add(chant)
          return
        }
        issues.push([term, query('.tb-formula')?.textContent])
      }
      for (let a=1; a<=9; a++) for (let b=1; b<=9; b++) {
        await test(a,b,a+'×'+b,'×',a+'×'+b+'＝'+(a*b))
        await test(a,b,(a*b)+'÷'+b,'÷',(a*b)+'÷'+b+'＝'+a)
      }
      return {issues, phrases:phrases.size}
    }""")
    assert results == {'issues': [], 'phrases':45}, results


def check(kind='chromium', assets=ROOT, screens=None, sweep=False):
    with tempfile.TemporaryDirectory(prefix='qt-toolbox-') as tmp, serve(tmp,asset_dir=assets) as (url,_), sync_playwright() as pw:
        engine = getattr(pw, kind)
        browser = engine.launch(executable_path=engine.executable_path)
        context = browser.new_context(viewport={'width':360,'height':800},has_touch=True,
                                      is_mobile=kind!='firefox',locale='zh-CN')
        external, errors = [], []

        def offline(route):
            link = route.request.url
            if not link.startswith(url):
                external.append(link)
                route.abort()
            elif assets!=ROOT and link.startswith(url+'media/'):
                # Isolated test builds can reuse the read-only local voice tree.
                local = ROOT/link[len(url):]
                assert local.resolve().is_relative_to(ROOT/'media')
                route.fulfill(path=local,content_type='audio/mpeg')
            else:
                route.continue_()

        context.route('**/*',offline)
        page=context.new_page()
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.set_default_timeout(6500)
        page.goto(url+'#tools')
        root=page.locator('.tb-root')

        def shot(name):
            assert_width(page)
            if screens:
                screens.mkdir(parents=True,exist_ok=True)
                page.screenshot(path=screens/(name+'.png'),full_page=True)

        def tap(t):
            root.get_by_text(t,exact=True).filter(visible=True).first.tap()

        def content(t):
            expect(root.get_by_text(t,exact=False).filter(visible=True).first).to_be_visible()

        def lookup(s):
            root.locator('.tb-search input').fill(s)

        def draw():
            svg=root.locator('.tb-ink:visible svg[role="img"]').last
            svg.scroll_into_view_if_needed()
            box=svg.bounding_box()
            x,y=box['x']+25,box['y']+25
            if kind=='firefox':
                # Touch-enabled Gecko headless can suppress mouse input.
                page.touchscreen.tap(x,y)
            else:
                page.mouse.move(x,y)
                page.mouse.down()
                page.mouse.move(x+60,y+50,steps=10)
                page.mouse.up()
            expect(svg.locator('g[stroke] path[d^="M "]').first).to_have_attribute('d',re.compile('^M '))

        content('méi yǒu')
        content('yān mò')
        content('看笔顺')
        shot('01-mobile')
        lookup('liang3')
        root.locator('.tb-matches').get_by_text('两',exact=True).tap()
        content('共 7 画')
        play = root.locator('.tb-play')
        expect(play).to_have_text('看笔顺')
        play.press('Enter')
        expect(play).to_have_text('暂停')
        play.press('Enter')
        root.get_by_role('button',name='回到起笔').tap()
        root.get_by_role('button',name='下一笔').tap()
        content('1 / 7')
        draw()
        tap('撤一笔')
        tap('收藏')
        page.reload()
        tap('我的收藏 1')
        root.locator('.tb-quick').get_by_text('两',exact=True).tap()
        content('共 7 画')
        lookup('mò')
        root.locator('.tb-matches').get_by_text('没',exact=True).tap()
        content('淹没')
        lookup('蝌')
        content('会认')
        content('蝌蚪')
        assert root.locator('.tb-classes a').first.get_attribute('href').startswith('#lesson/ca0101-')
        lookup('淹没')
        root.locator('.tb-breakdown').get_by_text('没',exact=True).tap()
        content('写一写「没」')
        lookup('非课内未知词')
        content('还没有收录')
        tap('数学动手屋')
        tap('看口诀')
        content('六七四十二')
        tap('把行和列换一换')
        tap('求商')
        tap('看口诀')
        content('六七四十二')
        page.evaluate("window.dispatchEvent(new CustomEvent('qt:tool-query',{detail:'42÷7'}))")
        expect(root.locator('.tb-dots')).to_have_attribute('aria-label','6 行，每行 7 个')
        tap('看口诀')
        expect(root.locator('.tb-formula')).to_have_text('42÷7＝6')
        shot('02-math')
        if sweep:
            sweep_math(page)
        tap('加减竖式')
        tap('算个位')
        content('个位满十')
        tap('算十位')
        content('得到 6 个十')
        tap('52−18')
        tap('算个位')
        content('个位不够减')
        tap('拨钟')
        content('8:15')
        tap('＋5 分')
        content('8:20')
        for label in ('七巧板','辨方向','小钱包','读刻度','草稿纸'):
            tap(label)
            assert_width(page)
        draw()
        tap('英语随身查')
        lookup('南瓜')
        content('I see a pumpkin.')
        expect(root.locator('.tb-link').first).to_contain_text('Unit 4 Autumn')
        shot('03-english')
        tap('盖住单词，试着写')
        dialog=root.get_by_role('dialog')
        expect(dialog).to_be_visible()
        assert 'pumpkin' not in dialog.inner_text().lower()
        draw()
        dialog.get_by_text('写好后核对').tap()
        expect(dialog.get_by_text('pumpkin',exact=True)).to_be_visible()
        dialog.get_by_text('核对好了').tap()
        lookup('short')
        content('个子矮的')
        content('短的')
        root.get_by_label('按英语单元查').select_option(label='二上 · Unit 4 Autumn')
        content('apple')
        page.evaluate("window.dispatchEvent(new CustomEvent('qt:tool-query',{detail:'pumpkin'}))")
        content('南瓜')
        page.set_viewport_size({'width':820,'height':1050})
        shot('04-tablet-en')
        tap('字词小词典')
        page.evaluate("window.dispatchEvent(new CustomEvent('qt:tool-query',{detail:'没'}))")
        content('看笔顺')
        shot('05-tablet')
        page.set_viewport_size({'width':1280,'height':900})
        shot('06-wide')
        assert not errors, errors
        assert not external, external
        browser.close()
        print('Toolbox verified:',kind)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--engine',default='chromium')
    parser.add_argument('--assets',type=Path,default=ROOT)
    parser.add_argument('--screens',type=Path)
    parser.add_argument('--sweep',action='store_true')
    args=parser.parse_args()
    check(args.engine,args.assets.resolve(),args.screens,args.sweep)
