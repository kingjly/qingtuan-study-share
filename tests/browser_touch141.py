"""1.5.1 mobile touch checks against client/dist and a disposable loopback server.

Playwright commits literal strings as a keyboard might. There is no microphone,
real speech recognizer, real device, subscription, or communication with a provider.
Chromium's DevTools input protocol is used for native touch drags. WebKit's
Playwright touchscreen supplies taps only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from browser_flow import ROOT, assert_width, expect, serve, sync_playwright
from school.router import FLASH
from school.storage import compact, set_value


def touch_drag(page, node, points):
    """Send a sequence of actual browser touch points, never a mouse drag."""
    node.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
    expect(node).to_be_in_viewport()
    frame = node.bounding_box()
    assert frame
    original_y = page.evaluate("scrollY")
    client = page.context.new_cdp_session(page)
    try:
        for i, (fx, fy) in enumerate(points):
            point = dict(x=frame['x'] + frame['width'] * fx, y=frame['y'] + frame['height'] * fy,
                         radiusX=3, radiusY=3)
            client.send("Input.dispatchTouchEvent",
                        dict(type='touchStart' if i == 0 else 'touchMove', touchPoints=[point]))
            page.wait_for_timeout(38)
        client.send("Input.dispatchTouchEvent", dict(type="touchEnd", touchPoints=[]))
        assert abs(page.evaluate("scrollY") - original_y) < 3, 'touch stroke scrolled the page'
    finally:
        client.detach()


def run(engine, width, height):
    demo = ROOT / '.work' / 'touch141' / f'{engine}-{width}'
    demo.mkdir(exist_ok=True, parents=True)
    calls = []
    submitted = []
    external = []
    errors = []

    def stub(token, model, prompt, image, budget):
        assert not image and model == FLASH and token == 'synthetic-only'
        calls.append(prompt)
        return json.dumps(dict(decision='符合要求', point='写出了自己的想法。',
                               tip='把这句话再说一遍吧。'), ensure_ascii=False), 8

    with (tempfile.TemporaryDirectory(prefix='青团触控 独立 ') as tmp,
          patch('school.router.transport', stub),
          patch('school.router.unlock', return_value='synthetic-only'),
          serve(tmp) as (url, study),
          sync_playwright() as pw):
        assert url.startswith('http://127.0.0.1:') and ':17652/' not in url
        (Path(tmp) / 'opendesign.dpapi').write_bytes(b'inert-placeholder')
        with study.store.connect(True, True) as db:
            set_value(db, 'tutor.settings', compact(dict(enabled=True, photos=False, limit=15,
                                                        caps={FLASH: dict(text=True)})))
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport=dict(width=width, height=height), device_scale_factor=1,
                                  is_mobile=True, has_touch=True, locale='zh-CN', permissions=[],
                                  service_workers='block')

        def fence(route):
            request = route.request
            if not request.url.startswith(url):
                external.append(request.url.split(':')[0])
                route.abort()
                return
            if request.url == url + 'api/tutor/ask':
                submitted.append(request.post_data_json['answer'])
            route.continue_()

        ctx.route('**/*', fence)
        page = ctx.new_page()
        page.set_default_timeout(13000)
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.on('response', lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)
        page.add_init_script("""
          window.touchStats = {starts:0, moves:0, taps:0};
          window.touchLog = [];
          for (const n of ['pointerdown','pointerup','click']) document.addEventListener(n, e => {
            window.touchLog.push([n,e.pointerId,e.isPrimary,e.defaultPrevented,e.target.tagName,e.target.closest('button')?.innerText?.slice(0,12)])
          },true);
          for(const [name,key] of [['pointerdown','starts'],['pointermove','moves'],['pointerup','taps']]){
            document.addEventListener(name,e=>{
              if(e.isTrusted && e.pointerType==='touch') window.touchStats[key]++;
            },{capture:true,passive:true});
          }
        """)

        def tap(label):
            page.get_by_text(label, exact=True).first.tap()

        def shot(key):
            assert_width(page)
            page.screenshot(path=demo / (key + '.png'), full_page=True)

        def enter(code, stage):
            lesson = study.bycode[code]
            page.goto(url + '#lesson/' + lesson)
            page.locator('.path > button').nth(['preview', 'review', 'practice', 'extend'].index(stage)).tap()
            ids = study.lessons[lesson]['stages'][stage]
            expect(page.locator('.question h1')).to_have_text(study.items[ids[0]]['prompt'])
            return [study.items[x] for x in ids]

        def commit_text(code, text):
            enter(code, 'extend')
            area = page.get_by_role('textbox', name='写下你的想法')
            area.tap()
            expect(area).to_be_focused()
            before = len(submitted)
            page.keyboard.insert_text(text)
            expect(area).to_have_value(text)
            assert len(submitted) == before, 'the field submitted while editing'
            shot(code + '-typed')
            tap('请青团看看')
            expect(page.locator('.coach-note')).to_contain_text('写出了自己的想法')
            expect(page.locator('.coach-original')).to_contain_text(text)
            assert len(submitted) == before + 1 and submitted[-1] == text
            assert text in calls[-1], 'the original committed text was not forwarded'
            tap('完成后核对')
            tap('我会了')
            page.locator('.feedback.positive').wait_for()
            shot(code + '-checked')

        try:
            response = page.goto(url)
            assert response and response.ok
            policy = response.headers.get('permissions-policy', '')
            assert 'microphone=(self)' in policy
            assert response.body() == (ROOT / 'client' / 'dist' / 'index.html').read_bytes()
            assert ctx.request.get(url + 'api/ping').json()['appVersion'] == '1.5.1'
            if engine == "chromium":
                assert page.evaluate("navigator.maxTouchPoints") > 0

            page.locator('.quest.e button').tap()
            page.locator('.option[data-value="苹果"]').tap()
            tap('确定')
            page.locator('.positive').wait_for()
            shot('home-choice')
            tap('下一项')
            page.locator('.option[data-value="南瓜"]').tap()
            tap('确定')
            page.locator('.positive').wait_for()
            tap('退出')
            page.locator('.quest').first.wait_for()

            items = enter('ca0101', 'practice')
            for item in items[:5]:
                expect(page.locator('.question h1')).to_have_text(item['prompt'])
                assert item['kind'] == 'choice'
                page.locator('.option[data-value="' + item['answer'] + '"]').tap()
                tap('确定')
                page.locator('.positive').wait_for()
                tap('下一项')
            expect(page.locator('.question h1')).to_have_text(items[5]['prompt'])
            page.locator('.choose-char').nth(1).tap()
            page.locator('.tian svg path').first.wait_for(state='attached')
            pen = page.locator('.tian svg').last
            ink = pen.locator(':scope > path')
            assert page.locator('.coach-input').count() == 0
            if engine == 'chromium':
                touch_drag(page, pen, [(0.29, 0.30), (0.38, 0.33), (0.46, 0.35),
                                       (0.51, 0.37), (0.56, 0.39), (0.65, 0.43)])
                expect(ink).to_have_count(1)
                assert ink.first.get_attribute('d').count(' L ') >= 2
                touch_drag(page, pen, [(0.6, 0.47), (0.52, 0.54), (0.48, 0.64), (0.42, 0.74)])
            else:
                pen.tap(position=dict(x=30, y=34))
                pen.tap(position=dict(x=47, y=45))
            expect(ink).to_have_count(2)
            shot('handwriting')
            tap('撤一笔')
            expect(ink).to_have_count(1)
            tap('清空')
            expect(ink).to_have_count(0)
            tap('退出')
            page.locator('.path').wait_for()

            enter('ma0703', 'practice')
            number = page.locator('.number-entry input')
            number.tap()
            expect(number).to_be_focused()
            page.keyboard.insert_text('六十三')
            expect(number).to_have_value('')
            page.keyboard.insert_text('63')
            expect(number).to_have_value('63')
            tap('确定')
            page.locator('.positive').wait_for()
            shot('number')
            tap('退出')
            page.locator('.path').wait_for()

            commit_text('ca0101', '小蝌蚪先长出后腿，再长出前腿，尾巴慢慢变短了。')
            commit_text('ea0401', 'These are apples. Those are pears.')
            assert len(submitted) == len(calls) == 2

            if engine == 'chromium':
                page.goto(url + '#today')
                page.locator('a[href="#coach"]').first.tap()
                file = page.get_by_label('从文件选择照片')
                file.set_input_files(dict(name='practice.png', mimeType='image/png',
                                          buffer=(demo / 'number.png').read_bytes()))
                canvas = page.locator('.photo-pad canvas')
                canvas.wait_for()
                page.wait_for_function("w => document.querySelector('.photo-pad canvas').width === w", arg=width)
                page.wait_for_timeout(1050)
                before = canvas.evaluate('el=>[el.width,el.height]')
                touch_drag(page, canvas, [(0.13, 0.17), (0.22, 0.19), (0.32, 0.23), (0.45, 0.26)])
                page.get_by_text('确认遮住', exact=True).scroll_into_view_if_needed()
                page.wait_for_timeout(620)
                tap('确认遮住')
                expect(page.get_by_text('交给家长看看', exact=True)).to_be_visible()
                page.wait_for_function("""()=>{let c=document.querySelector('.photo-pad canvas')
                    return c.getContext('2d').getImageData(c.width*.24,c.height*.21,1,1).data[0] === 36}""")
                tap('裁剪')
                touch_drag(page, canvas, [(0.09, 0.10), (0.21, 0.32), (0.41, 0.49), (0.83, 0.85)])
                page.get_by_text('确认裁剪', exact=True).scroll_into_view_if_needed()
                page.wait_for_timeout(620)
                tap('确认裁剪')
                expect(page.get_by_text('交给家长看看', exact=True)).to_be_visible()
                page.wait_for_function("""([w,h])=>{let c=document.querySelector('.photo-pad canvas')
                    return c.width < w && c.height < h}""", arg=before)
                shot('touch-photo')
                tap('交给家长看看')
                tap('撤回')
                expect(page.get_by_text('撤回', exact=True)).to_have_count(0)
                assert len(calls) == 2

            stats = page.evaluate('window.touchStats')
            assert stats['starts'] >= 24 and stats['taps'] >= 24, stats
            if engine == 'chromium':
                assert stats['moves'] >= 8, stats
            assert not external and not errors, (external, errors)
            print(engine, width, height, 'PASS', stats, 'keyboard text=2 / voice recognition=not tested',
                  'drags=' + ('yes' if engine == 'chromium' else 'tap only'), flush=True)
        except Exception:
            page.screenshot(full_page=True, path=demo / 'failed.png')
            print(engine, page.url, errors, page.evaluate('window.touchStats'),page.evaluate('window.touchLog.slice(-20)'),
                  page.locator('body').inner_text()[-540:], flush=True)
            raise
        finally:
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', choices=['chromium', 'webkit'], default='chromium')
    parser.add_argument('--tablet', action='store_true')
    args = parser.parse_args()
    run(args.engine, *( (820, 1180) if args.tablet else (390, 844) ))

