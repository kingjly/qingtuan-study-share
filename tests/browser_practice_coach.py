"""Exercise contextual help with disposable data and a deterministic local responder."""
import argparse
import json
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from browser_flow import ROOT, assert_width, click, expect, serve, sync_playwright
from school.router import FLASH, Unavailable
from school.storage import compact, set_value


def exercise(browser_name='chromium', assets=None, screens=None):
    calls = []
    unblock = threading.Event()

    def respond(token, model, prompt, image, budget):
        assert token == 'isolated-inert-value' and model == FLASH and not image
        calls.append(prompt)
        if len(calls) == 1:
            assert unblock.wait(10)
            reply = dict(decision='再试一次', point='写到了小蝌蚪。', tip='想想它的尾巴会怎样变化？')
        elif len(calls) == 2:
            reply = dict(decision='符合要求', point='顺序很清楚。', tip='把成长过程讲给家人听吧。')
        elif len(calls) == 3:
            reply = dict(tip='先看个位，两个数加起来够十吗？')
        elif len(calls) == 4:
            reply = dict(tip='把十个一换成一个十。')
        else:
            raise Unavailable('网络暂时不可用。')
        return json.dumps(reply, ensure_ascii=False), 12

    with (tempfile.TemporaryDirectory(prefix='学堂 做题辅导 ') as tmp,
          patch('school.router.transport', respond), patch('school.router.unlock', return_value='isolated-inert-value'),
          serve(tmp) as (url, study), sync_playwright() as pw):
        def enable(flag):
            with study.store.connect(True, True) as db:
                set_value(db, 'tutor.settings', compact(dict(
                    enabled=flag, photos=False, limit=20, caps={FLASH: dict(text=True)})))
        (Path(tmp) / 'opendesign.dpapi').write_bytes(b'test-placeholder')
        enable(True)
        browser = getattr(pw, browser_name).launch()
        p = browser.new_page(viewport=dict(width=360, height=800), has_touch=True,
                             is_mobile=browser_name != 'firefox', locale='zh-CN')
        p.set_default_timeout(8000)
        errors, requests = [], []

        def guard(route):
            path = route.request.url
            if not path.startswith(url):
                errors.append('non-local request')
                route.abort()
                return
            rel = path[len(url):].split('?', 1)[0].split('#', 1)[0]
            if rel.startswith('api/tutor/'):
                requests.append(rel)
            if assets and (not rel or rel.startswith('assets/')):
                route.fulfill(path=assets / (rel or 'index.html'))
            else:
                route.continue_()

        def enter(code, stage):
            key = study.bycode[code]
            p.goto(url + '#lesson/' + key)
            p.locator('.path > button').nth(['preview', 'review', 'practice', 'extend'].index(stage)).click()
            first = study.lessons[key]['stages'][stage][0]
            expect(p.locator('.question h1')).to_have_text(study.items[first]['prompt'])

        def shot(key):
            assert_width(p)
            if screens:
                screens.mkdir(parents=True, exist_ok=True)
                p.screenshot(full_page=True, path=screens / (key + '.png'))

        p.route('**/*', guard)
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('response', lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)
        try:
            enter('ca0101', 'extend')
            field = p.get_by_label('写下你的想法')
            expect(field).to_be_visible()
            assert not requests and not calls
            assert '讲清什么时候长腿' not in p.locator('.question').inner_text()
            field.fill('有小蝌蚪。')
            click(p, '请青团看看')
            p.locator('.coach-wait').wait_for()
            expect(p.get_by_text('完成后核对', exact=True)).to_be_enabled()
            click(p, '退出')
            p.locator('.path').wait_for()
            unblock.set()
            enter('ca0101', 'extend')
            expect(p.locator('.coach-note')).to_contain_text('写到了小蝌蚪')
            expect(p.locator('.coach-original')).to_contain_text('有小蝌蚪')
            assert len(calls) == 1
            shot('first')
            click(p, '我再改改')
            expect(field).to_have_value('有小蝌蚪。')
            field.fill('小蝌蚪长出腿，尾巴变短，变成了小青蛙。')
            click(p, '再请青团看看')
            expect(p.locator('.coach-note').first).to_contain_text('顺序很清楚')
            assert len(calls) == 2
            shot('revised')
            click(p, '完成后核对')
            expect(p.locator('.train-check')).to_contain_text('讲清什么时候长腿')
            expect(p.get_by_text('我再改改', exact=True)).to_have_count(0)
            click(p, '我会了')
            click(p, '看看收获')
            click(p, '看看刚才学了什么')
            click(p, '回顾青团的建议')
            expect(p.locator('.review-coach .coach-note').first).to_contain_text('顺序很清楚')
            shot('review')

            enter('ma0703', 'practice')
            assert p.locator('.practice-coach').count() == 0
            p.locator('.number-entry input').fill('53')
            click(p, '确定')
            click(p, '换个提示')
            expect(p.locator('.coach-note').first).to_contain_text('先看个位')
            assert '63' not in p.locator('.question').inner_text()
            shot('hint')
            click(p, '看示范')
            click(p, '换个例子')
            expect(p.locator('.coach-note').first).to_contain_text('把十个一换成一个十')
            assert '63' not in p.locator('.question').inner_text()
            shot('example')
            p.locator('.number-entry input').fill('63')
            click(p, '确定')
            p.locator('.positive').wait_for()
            click(p, '请青团讲一讲')
            p.locator('.coach-off').wait_for()
            expect(p.get_by_text('下一项', exact=True)).to_be_enabled()
            assert len(calls) == 5
            with study.store.connect() as db:
                assert db.execute("SELECT count(*) FROM work WHERE result='helped'").fetchone()[0] == 1
                assert db.execute("SELECT count(*) FROM work WHERE result='open'").fetchone()[0] == 1
            enable(False)
            p.goto(url)
            p.reload()
            p.locator('.quest').first.wait_for()
            p.goto(url + '#lesson/' + study.bycode['ca0101'])
            p.locator('.path > button').nth(3).click()
            click(p, '看看刚才学了什么')
            click(p, '回顾青团的建议')
            expect(p.locator('.review-coach .coach-note').first).to_contain_text('顺序很清楚')
            assert len(calls) == 5 and not errors, errors
            print(browser_name, 'PASS · returned feedback, edit, local check, layered hints, fallback and offline history')
        except Exception:
            print(errors, p.url, p.locator('body').inner_text()[-580:])
            raise
        finally:
            unblock.set()
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', default='chromium')
    parser.add_argument('--assets', type=Path)
    parser.add_argument('--screens', type=Path)
    args = parser.parse_args()
    exercise(args.engine, args.assets, args.screens)

