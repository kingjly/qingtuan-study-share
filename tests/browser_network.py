"""Exercise the real parent UI and both sockets with fresh local browser profiles."""
from browser_flow import *
from browser_family import unlock
from household import MOCK,PUBLIC,household

def run(kind='chromium',screens=None):
    errors=[];external=[]
    interfaces=[PUBLIC]
    with tempfile.TemporaryDirectory(prefix='网络与备份 ') as tmp, sync_playwright() as pw, household(tmp,interfaces) as (url,net,app):
        engine=getattr(pw,kind)
        browser=engine.launch(executable_path=engine.executable_path)
        via=f'http://{MOCK.address}:{net.port}/'
        def guard(route):
            if route.request.url.startswith((url,via,'blob:')):route.continue_()
            else:external.append(route.request.url);route.abort()
        def window(w,h,ctx=None):
            ctx=ctx or browser.new_context(viewport=dict(width=w,height=h),has_touch=w<1200,is_mobile=kind!='firefox' and w<1100,locale='zh-CN',accept_downloads=True)
            ctx.route('**/*',guard)
            p=ctx.new_page()
            p.set_default_timeout(9200)
            p.on('pageerror',lambda e:errors.append(str(e)))
            return p
        pc=window(1366,870)
        pad=window(768,1024)
        try:
            unlock(pc,url,first=True)
            click(pc,'家庭设置')
            expect_text(pc,'当前网络未标为专用')
            assert pc.get_by_text('开启家庭访问',exact=True).count()==0
            picture(pc,screens,'仅本机-电脑')
            interfaces.append(MOCK)
            click(pc,'刷新网络')
            expect_text(pc,'开启家庭访问')
            pc.get_by_role('checkbox',name='记住家庭网络',exact=False).check()
            click(pc,'开启家庭访问')
            pc.locator('.home-qr').wait_for()
            assert pc.locator('.copy-row input').input_value()==via
            from dataclasses import replace
            interfaces[:]=[replace(MOCK,identity='office')]
            expect(pc.get_by_text('等待连接已记住的家庭网络',exact=True)).to_be_visible(timeout=12000)
            assert not pc.locator('.home-qr').count() and not pc.locator('.local-choice').count()
            assert not net.listener
            interfaces[:]=[MOCK]
            pc.locator('.home-qr').wait_for(timeout=12000)
            assert pc.locator('.copy-row input').input_value()==via
            if kind=='chromium':
                import io
                sys.path.append(str(ROOT/'.work/tools'))
                import zxingcpp
                from PIL import Image
                code=zxingcpp.read_barcode(Image.open(io.BytesIO(pc.locator('.home-qr').screenshot())))
                assert code and code.text==via,(code,via)
            other=window(1366,870,pc.context)
            other.goto(url+'#parent')
            expect_text(other,'解锁')
            assert other.locator('.parent-nav').count()==0
            other.close()
            pad.goto(via)
            expect_text(pad,'请家长在电脑上确认')
            ticket=pad.locator('.pin').inner_text()
            assert len(ticket)==6
            picture(pad,screens,'配对-平板')
            click(pc,'刷新列表')
            expect(pc.locator('.pair-digits')).to_have_text(ticket)
            pc.locator('.device-approve input').fill('客厅平板')
            picture(pc,screens,'二维码与配对-电脑')
            click(pc,'确认这台设备')
            expect_text(pc,'已确认，请在新设备')
            click(pad,'刷新状态',True) if pad.locator('.pin').count() else None
            pad.locator('.quest').first.wait_for()
            assert_width(pad)
            entry(pad,0,True)
            submit(pad,'pó',True)
            expect_text(pad,'答对啦')
            print(kind,'家庭网络与设备确认通过',flush=True)
            assert check_db(tmp,'SELECT count(*) FROM attempts')==1
            with pc.expect_download() as info:click(pc,'下载学习备份')
            archive=Path(tmp)/'独立备份.sqlite3'
            info.value.save_as(archive)
            with closing(sqlite3.connect(archive)) as db:
                assert db.execute('select count(*) from attempts').fetchone()[0]==1
                assert not db.execute("SELECT name FROM sqlite_master WHERE name IN ('preferences','sessions','devices')").fetchall()
            click(pad,'下一项',True)
            submit(pad,'雀',True)
            expect_text(pad,'答对啦')
            assert check_db(tmp,'SELECT count(*) FROM attempts')==2
            click(pc,'从学堂备份恢复')
            pc.locator('.file-choice input').set_input_files(dict(name='损坏的备份.sqlite3',mimeType='application/octet-stream',buffer=b'not-a-backup'))
            pc.locator('.backup input[type=checkbox]').check()
            click(pc,'确认恢复')
            expect_text(pc,'请选择青团学堂下载的完整备份')
            assert check_db(tmp,'SELECT count(*) FROM attempts')==2
            pc.locator('.file-choice input').set_input_files(archive)
            expect(pc.get_by_text('确认恢复',exact=True)).to_be_disabled()
            pc.locator('.backup input[type=checkbox]').check()
            click(pc,'确认恢复')
            expect_text(pc,'恢复完成')
            assert check_db(tmp,'SELECT count(*) FROM attempts')==1
            assert len(list((Path(tmp)/'backups').glob('*sqlite3')))==1
            picture(pc,screens,'已恢复-电脑')
            pad.reload()
            click(pad,'继续学习',True)
            expect_text(pad,'山（')
            click(pad,'退出',True)
            unlock(pad,via)
            pad.set_viewport_size(dict(width=360,height=800))
            click(pad,'家庭设置',True)
            expect_text(pad,'已确认的家庭设备')
            assert pad.get_by_text('下载学习备份').count()==0
            assert_width(pad)
            picture(pad,screens,'异机设置-手机')
            click(pc,'更换家长口令')
            inputs=pc.locator('.security input')
            for i,v in enumerate(['家庭测验135','example-change-724','example-change-724']):inputs.nth(i).fill(v)
            with pc.expect_request("**/api/unlock"):
                click(pc,'保存新口令')
            # Exercise a session refresh while the old cookie is being rotated.
            pc.evaluate("()=>window.dispatchEvent(new Event('qt:session'))")
            expect_text(pc,'家长口令已经更换')
            expect(pc.locator('.parent-nav')).to_be_visible()
            pad.reload()
            expect_text(pad,'解锁')
            unlock(pad,via,'example-change-724')
            click(pad,'锁定并返回学堂',True)
            pad.locator('.quest').first.wait_for()
            entry(pad,0,True)
            click(pc,'撤销授权')
            click(pc,'确认撤销')
            expect_text(pc,'已撤销授权')
            expect(pad.get_by_text('这台设备的授权已失效。')).to_be_visible(timeout=10500)
            click(pc,'关闭家庭访问')
            click(pc,'确认关闭')
            expect_text(pc,'仅在这台电脑上使用')
            assert net.listener is None
            click(pc,'停止服务')
            click(pc,'确认停止')
            expect_text(pc,'学堂已停止')
            assert net.quit.is_set()
            assert not errors and not external,(errors,external)
            print(kind,'备份恢复、密码修改、答题中撤销、停止服务通过',flush=True)
        except Exception:
            import traceback
            traceback.print_exc()
            for p,name in [(pc,'network-pc'),(pad,'network-pad')]:
                if p.is_closed():continue
                print(name,p.url,p.locator('body').inner_text()[:430],flush=True)
                picture(p,screens,'debug-'+name)
            print(errors,external)
            raise
        finally:browser.close()
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--engine',default='chromium')
    a.add_argument('--screens',type=Path)
    options=a.parse_args()
    run(options.engine,options.screens)

