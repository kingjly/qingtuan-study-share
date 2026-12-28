"""Run two actual Windows releases against one disposable, synthetic family directory.
With --lan, the host additionally accesses an explicitly chosen private adapter from this PC.
The desktop's normal data directory and firewall aren't changed.
"""
import argparse, json, secrets, socket, tempfile, zipfile
from pathlib import Path
from uuid import uuid4
import httpx
from frozen import boot,ROOT

def ok(r):
    assert r.is_success,(r.url,r.status_code,r.text[:180])
    return r.json()

def exercise(archive,prior,address):
    pin=secrets.token_urlsafe(15)
    course=json.loads((ROOT/'content/courses.json').read_text('utf8'))
    lesson=next(k for k in course['lessons'] if k.startswith('ma0405'))
    with socket.socket() as sk:
        sk.bind(('127.0.0.1',0))
        port=sk.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='模拟更新 ') as dr:
        root=Path(dr)
        if archive.suffix=='.zip':
            with zipfile.ZipFile(archive) as z:z.extractall(root)
            current=root/'青团学堂/青团学堂.exe'
        else:current=archive
        data=root/'独立测试记录'
        with boot(prior,data,port) as (_,c,meta):
            assert meta['setup']
            ok(c.get('/api/gate'))
            ok(c.post('/api/unlock',json=dict(pin=pin,action='setup')))
            ok(c.post('/api/parent/position',json=dict(subject='m',lesson=lesson)))
            day=ok(c.get('/api/home'))['day']
            parent=ok(c.post('/api/parent/tasks',json=dict(day=day,lesson=lesson,amount=1)))
            q=ok(c.post('/api/study',json={'task':parent['id']}))['questions'][0]
            ok(c.post('/api/event',json=dict(id=uuid4().hex,work=q['work'],revision=0,how='try',
                                            answer=course['items'][q['id']]['answer'])))
            prior_version=ok(c.get('/api/ping')).get('appVersion','')
            coach=None
            if prior_version.startswith('1.4'):
                before=ok(c.get('/api/parent/tutor'))
                assert not before['ready']
                coach=ok(c.post('/api/parent/tutor/generate',json=dict(lesson=lesson,topic='times',scope='topic',
                    lane='口诀求积',mode='base',amount=2,epoch=before['epoch'],seed=uuid4().hex)))
                original=ok(c.get('/api/parent/tutor/doc/'+coach['id']))['data']['items']
                assert len(original)==2
            if prior_version.startswith(('1.3','1.4')):
                draft=ok(c.post('/api/parent/training',json=dict(day=day,topic='times',lane='口诀求积',mode='base',amount=2)))
            else:draft=None
            old=c.get('/api/parent/backup').content
            assert old.startswith(b'SQLite')
            previous=ok(c.get('/api/parent/report',params=dict(day=day)))['counts']
            assert previous['completed']==1
            assert c.post('/api/parent/stop').is_success
        with boot(current,data,port) as (_,c,meta):
            assert not meta['setup'] and meta['port']==port
            assert ok(c.get('/api/ping'))['appVersion']=='1.5.1'
            if not coach:assert list((data/'backups').glob('更新前-*.sqlite3'))
            ok(c.get('/api/gate'))
            ok(c.post('/api/unlock',json=dict(pin=pin)))
            assert len(ok(c.get('/api/catalog'))['training'])==14
            assert ok(c.get('/api/home'))['tasks'][0]['done']==1
            assert ok(c.get('/api/parent/report',params=dict(day=day)))['counts']==previous
            assert not ok(c.get('/api/parent/training'))['details']
            info=ok(c.get('/api/parent/tutor'))
            assert not info['ready']
            if coach:
                restored=ok(c.get('/api/parent/tutor/doc/'+coach['id']))
                assert restored['state']=='draft' and restored['data']['items']==original
                published=ok(c.post('/api/parent/tutor/publish',json=dict(id=coach['id'],version=restored['version'],
                    epoch=info['epoch'],lesson=lesson,topic='times',items=original,day=day,checked=True)))
                task=next(t for t in ok(c.get('/api/home'))['tasks'] if t['id']==published['task'])
                assert task['tutorDoc']==coach['id'] and task['tutorOrigin']=='本地组题'
                print('旧版 1.4 草稿保留，能继续发布并回看出处',flush=True)
            if draft:
                assert draft['id'] in [v['id'] for v in ok(c.get('/api/home'))['tasks']]
            assert c.post('/api/parent/restore',content=old,headers={'x-confirm':'restore'}).is_success
            assert ok(c.get('/api/home'))['positions']['m']==lesson
            assert ok(c.get('/api/parent/report',params=dict(day=day)))['counts']==previous
            if draft:
                assert draft['id'] in [v['id'] for v in ok(c.get('/api/home'))['tasks']]
                ok(c.delete('/api/parent/tasks/'+draft['id']))
            if coach:assert ok(c.get('/api/parent/tutor/doc/'+coach['id']))['state']=='draft'
            print('旧版实程序写入、计划、口令、历史简报和恢复旧备份通过',flush=True)
            task=ok(c.post('/api/parent/training',json=dict(day=day,topic='times',lane='口诀求积',mode='base',search='六八',amount=1)))
            assert task['total']==1
            def answer(browser):
                group=ok(browser.post('/api/study',json={'task':task['id']}))
                q=group['questions'][0]
                assert q['kind']=='number'
                payload=dict(work=q['work'],id=uuid4().hex,revision=q['revision'],how='try',answer='48',epoch=group['epoch'])
                assert ok(browser.post('/api/event',json=payload))['question']['result']=='independent'
                assert ok(c.post('/api/event',json=payload))['status']=='replayed'
                assert ok(c.get('/api/parent/training'))['stats']['independent']==1
                assert ok(c.get('/api/parent/report',params=dict(day=day)))['counts']['completed']==2
            if address:
                url=ok(c.post('/api/parent/network',json=dict(address=address,remember=False)))['url']
                try:
                    with httpx.Client(base_url=url,trust_env=False,timeout=10,headers={'x-qingtuan':'home'}) as b:
                        assert ok(b.get('/api/ping'))['appVersion']=='1.5.1'
                        gate=ok(b.get('/api/gate'))
                        assert gate['state']=='pending'
                        req=next(v for v in ok(c.get('/api/parent/devices')) if v['pin']==gate['pin'])
                        ok(c.post('/api/parent/devices',json=dict(id=req['id'],allow=True)))
                        assert ok(b.get('/api/gate'))['state']=='ok'
                        assert b.get('/api/parent/training').status_code==403
                        answer(b)
                        print('本机经真实专用网卡回访、配对、权限、作答去重通过',flush=True)
                finally:
                    assert not ok(c.post('/api/parent/network',json=dict(address='')))['address']
            else:answer(c)
            fresh=c.get('/api/parent/backup').content
            assert c.post('/api/parent/restore',content=fresh,headers={'x-confirm':'restore'}).is_success
            assert ok(c.get('/api/parent/training'))['details'][0]['grade']=='待巩固'
            assert c.post('/api/parent/stop').is_success
        import shutil
        rollback=root/'旧版本回退演练'
        rollback.mkdir()
        shutil.copy2(data/'devices.sqlite3',rollback/'devices.sqlite3')
        (rollback/'study.sqlite3').write_bytes(old)
        with boot(prior,rollback,port) as (_,c,meta):
            assert not meta['setup']
            ok(c.get('/api/gate'))
            ok(c.post('/api/unlock',json=dict(pin=pin)))
            assert ok(c.get('/api/parent/report',params=dict(day=day)))['counts']==previous
            assert ok(c.get('/api/home'))['positions']['m']==lesson
            if draft:assert draft['id'] in [v['id'] for v in ok(c.get('/api/home'))['tasks']]
            assert c.post('/api/parent/stop').is_success
        print('专项、原课、备份还原、回退旧程序和旧数据通过。临时进程已结束。',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    parser.add_argument('prior',type=Path)
    parser.add_argument('--lan',default='')
    args=parser.parse_args()
    exercise(args.archive.resolve(),args.prior.resolve(),args.lan)

