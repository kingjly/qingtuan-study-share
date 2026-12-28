"""Exercise the local parent's opt-in UI. No OS trust changes or external traffic."""
import argparse
import hashlib
from pathlib import Path
import ssl
import tempfile

import httpx
from playwright.sync_api import expect, sync_playwright
from browser_flow import click, assert_width, expect_text
from browser_family import unlock
from household import household, MOCK
from school.network import bind
from school.web import OfflineFiles


def run(engine='chromium', dist=None, screens=None):
    with tempfile.TemporaryDirectory(prefix='qt-voice-ui-') as home, household(home) as (url, net, app), sync_playwright() as pw:
        if dist:
            next(route for route in app.routes if route.name == 'pages').app = OfflineFiles(directory=dist, html=True)
        browser = getattr(pw, engine).launch(executable_path=getattr(pw, engine).executable_path)
        page = browser.new_page(viewport=dict(width=1240, height=850), locale='zh-CN', accept_downloads=True)
        errors = []

        def fence(route):
            if route.request.url.startswith((url, 'blob:')):
                route.continue_()
            else:
                errors.append(route.request.url)
                route.abort()

        page.route('**/*', fence)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_default_timeout(12000)
        try:
            unlock(page, url, first=True)
            click(page, '家庭设置')
            click(page, '开启家庭访问')
            page.locator('.home-qr').wait_for()
            old = page.locator('.copy-row input').input_value()
            click(page, '设置语音入口')
            field = page.locator('.voice-port input')
            field.fill(str(net.port))
            expect(page.get_by_text('开启语音入口', exact=True)).to_be_disabled()
            with bind(MOCK.address, 0) as available:
                port = available.getsockname()[1]
            field.fill(str(port))
            click(page, '开启语音入口')
            expect_text(page, 'HTTPS 已开启')
            expect(page.locator('.voice-network .copy-row input')).to_have_value(f'https://{MOCK.address}:{port}/')
            with page.expect_download() as download:
                click(page, '下载家庭证书')
            der = download.value.path().read_bytes()
            digest = hashlib.sha256(der).hexdigest().upper()
            assert digest == page.locator('.voice-trust code').inner_text().replace(' ', '')
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.load_verify_locations(cadata=der)
            with httpx.Client(base_url=f'https://{MOCK.address}:{port}/', trust_env=False, verify=ctx) as pad:
                ticket = pad.get('api/gate').json()
                click(page, '刷新列表')
                expect(page.locator('.pair-digits')).to_have_text(ticket['pin'])
                expect(page.locator('.device-name .local-tag')).to_have_text('语音入口')
                click(page, '确认这台设备')
                expect_text(page, '已确认，请在新设备')
                assert pad.get('api/gate').json()['state'] == 'ok'
                click(page, '手机和平板怎样安装或移除')
                for width in (1240, 768, 360):
                    page.set_viewport_size(dict(width=width, height=890))
                    assert_width(page)
                    if screens:
                        screens.mkdir(parents=True, exist_ok=True)
                        page.locator('.voice-network').screenshot(path=screens/f'{engine}-{width}.png')
                click(page, '关闭语音入口')
                click(page, '确认关闭语音入口')
                expect_text(page, '按需开启')
                assert not net.voice.listener and net.current == MOCK
                assert old == page.locator('.copy-row input').input_value()
                assert not errors, errors
            print(engine, '安全入口、证书核对、独立配对、关闭保留原地址通过')
        finally:
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', default='chromium')
    parser.add_argument('--client-dist', type=Path)
    parser.add_argument('--screens', type=Path)
    args = parser.parse_args()
    run(args.engine, args.client_dist, args.screens)
