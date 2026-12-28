"""End-to-end acceptance of the shared learning ledger using non-personal test data."""
from datetime import timedelta
import json,sqlite3,uuid
from pathlib import Path
import pytest
from test_learning import family
from test_access import device,TestNetwork
from school.web import create_app
from school import words
from school.reports import summary
from school.skill_bank import TOPICS,plain
from school.storage import BASE
from fastapi import HTTPException

def prepare(s,c):
    for sub in 'cme':
        s.set_position(c,sub,s.ordered[sub][-1])
    return s.training

def config(topic='times',lane='补因数',**kwargs):
    return dict(dict(topic=topic,amount=5,lane=lane,mode='base'),**kwargs)

def submit(s,c,q,how='try',answer=None):
    if answer is None:
        answer=json.loads(c.execute("SELECT snapshot FROM work WHERE id=?",(q['work'],)).fetchone()[0]).get('answer','pass')
    return s.event(c,uuid.uuid4().hex,q['work'],q['revision'],how,answer)['question']

def test_all_topics_and_bank(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        assert len(d.menu)==14
        for topic,(sub,*_) in TOPICS.items():
            for term in 'ab':
                cfg=config(topic,'',book=sub+term,mode='mix')
                assert d.preview(c,cfg)['total']>0
                act=s.study(c,training=cfg)
                assert all(q['lesson'][:2]==sub+term for q in act['questions'])
                for q in act['questions']:
                    assert not q.get('answer')
                    if q.get('listen'):assert 'text' not in q['audio'][0]
                    if q.get('selfRate'):assert not q.get('checkText') and not q.get('solutionClip')
                    assert submit(s,c,q,'finish' if q['kind'] in ('open','speak') else 'try')['result']
        cards=d.bank.cards.values()
        for v in cards:
            q=v.q
            if q['kind']=='choice':
                assert q['answer'] in q['options'] and len(set(q['options']))>=2
            if v.lane in ('平翘舌','前后鼻音'):
                assert len(set(map(plain,q['options'])))==2 and q['listen']
            for clip in q.get('audio',[])+([q['solutionClip']] if q.get('solutionClip') else []):
                assert (BASE/clip['src'].lstrip('/')).is_file()
            if 'answer' in q:assert len(q['hints'])==2 and q['why']
            assert v.lesson in s.lessons
        facts={v.label for v in cards if v.lane=='口诀求积' and not v.deep}
        assert facts=={f'{i} × {j}' for i in range(1,10) for j in range(i,10)}
        assert len(set(v.face for v in cards if v.lane=='看图说词'))>=85
        assert all(any(v.deep for v in d.bank.topics[t]) for t in TOPICS)

def test_pins_merge_across_devices_and_recheck(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        cfg=config(day=s.today(),tables=[6,7])
        choices=list(d.options(c,cfg))
        a,b,k=[next(v for v in choices if v.face==f) for f in ('?x6=24','?x7=42','?x7=21')]
        assignment=d.assign(c,dict(cfg,pins=[a.id,b.id]))
        for v in (a,k):
            cfg_free=config(search=v.q['prompt'],amount=1)
            g=s.study(c,training=cfg_free)
            q=g['questions'][0]
            assert q['id']==v.id,(q['id'],v.id)
            assert submit(s,c,q)['result']=='independent'
            assert submit(s,c,q)['result']=='independent'
        p=s.home(c)['tasks'][0]
        assert p['done']==2 and p['total']==5 and b.id in p['items']
        act=s.study(c,task=assignment['id'])
        second=s.study(c,task=assignment['id'])
        assert [q['work'] for q in act['questions']]==[q['work'] for q in second['questions']]
        assert len(set(act['plan']['items']))==5
        assert s.home(c)['resume']['done']==2
        q=next(x for x in act['questions'] if x['id']==b.id)
        h=submit(s,c,q,'help','')
        assert submit(s,c,h)['result']=='helped'
        assert s.home(c)['tasks'][0]['done']==3
        assert d.status(c)[b.target]['grade']==0
        assert d.report(c)['stats']['done']==3
        rep=d.assign(c,dict(cfg,pins=[a.id],repeat=True,amount=1))
        assert s.study(c,task=rep['id'])['questions'][0]['result'] is None
        clk[0]+=timedelta(days=1)
        due=next(t for t in s.home(c)['tasks'] if t.get('training') and t['source']=='due')
        nextday=s.study(c,task=due['id'])
        assert len(nextday['questions'])==3
        for q in nextday['questions']:
            v=d.bank.cards[q['id']]
            assert v.face not in (a.face,b.face,k.face)
            submit(s,c,q)
        assert d.status(c)[a.target]['grade']==2
        assert d.status(c)[b.target]['grade']==1
        assert d.report(c)['stats']['independent']==3

def test_advance_and_rollback(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=s.training
        cfg=config(lane='口诀求积',tables=[5],amount=10)
        assert d.preview(c,cfg)['total']==0
        preview=s.study(c,training=dict(cfg,ahead=True))
        q=preview['questions'][0]
        bad=submit(s,c,q,'try','99')
        assert submit(s,c,bad)['result']
        assert not s.mistakes(c) and not d.status(c)
        assert not s.home(c)['stats']['done'] and len(d.report(c)['ahead'])==1
        s.set_position(c,'m',s.bycode['ma0104'])
        assert not any(t['source']=='due' for t in s.home(c)['tasks'])
        assert d.preview(c,cfg)['total']==5
        assert d.preview(c,dict(cfg,tables=[6]))['total']==0
        act=s.study(c,training=cfg)
        assert len(act['questions'])==5
        assert all(x['result'] is None for x in act['questions'])
        submit(s,c,act['questions'][0])
        s.set_position(c,'m','')
        assert not s.home(c)['resume']
        clk[0]+=timedelta(days=1)
        assert not any(t['source']=='due' for t in s.home(c)['tasks'])
        s.set_position(c,'m',s.bycode['ma0104'])
        assert any(t.get('training') for t in s.home(c)['tasks'])

def test_paper_checks_sheet_and_backup(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        cfg=config('write','词语听写',search='海洋',amount=1)
        q=s.study(c,training=cfg)['questions'][0]
        assert '海洋' not in str(q)
        submit(s,c,q,'finish','pass')
        assert q['work'] in d.report(c)['checks']
        d.inspect(c,q['work'],'again','洋')
        r=d.report(c)['details'][0]
        assert (r['selfmark'],r['verdict'],r['mistake'])==('pass','again','洋')
        assert words.state(s,c,'ca')['marks']['ca0102/write/洋']==2
        assert 'ca0102/read/洋' not in words.state(s,c,'ca')['marks']
        single=next(p for p in s.home(c)['tasks'] if p.get('training')=='write')
        assert [d.bank.cards[k].label for k in single['items']]==['洋']
        submit(s,c,s.study(c,task=single['id'])['questions'][0],'finish','pass')
        words.sheet(s,c,'ca',['台灯','海洋'],s.store.epoch,[])
        t=s.study(c,training=config('write','老师听写单',amount=1,search='台灯'))['questions'][0]
        submit(s,c,t,'finish','pass')
        words.sheet(s,c,'ca',[],s.store.epoch,['台灯','海洋'])
        assert any(x['label']=='台灯' for x in d.report(c)['details'])
        assert not d.report(c)['stats']['independent']
        clk[0]+=timedelta(days=1)
        due=[p for p in s.home(c)['tasks'] if p.get('training')]
        assert {d.bank.cards[k].label for x in due for k in x['items']}=={'海洋','洋'}
    data=s.store.download()
    s.store.restore(data)
    with s.store.connect() as c:assert len(d.report(c)['details'])==3

def test_drill_permissions(tmp_path):
    app=create_app(tmp_path,network=TestNetwork())
    user=device(app);user.get('/api/gate')
    cfg=config()
    assert user.get('/api/parent/training').status_code==403
    assert user.post('/api/study',json={'training':dict(cfg,pins=['notallowed'])}).status_code==422
    assert user.post('/api/parent/training/limit',json={'amount':5}).status_code==403
    assert user.post('/api/unlock',json=dict(action='setup',pin='test-drills')).is_success
    s=app.state.study
    assert user.post('/api/parent/position',json={'subject':'m','lesson':s.bycode['ma0405']}).is_success
    assert user.post('/api/parent/training/limit',json={'amount':5}).is_success
    cfg['day']=s.today()
    assert user.post('/api/parent/training',json=cfg).is_success
    tasks=user.get('/api/home').json()['tasks']
    assert sum(t['total'] for t in tasks)==5
    assert tasks[0]['training']=='times'
    assert user.delete('/api/parent/tasks/'+tasks[0]['id']).is_success
    assert not any(t.get('training') for t in user.get('/api/home').json()['tasks'])


def test_mistake_retry_and_midnight(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        group=s.study(c,training=config(amount=2,tables=[7]))
        q,late=group['questions']
        bad=submit(s,c,q,'try','99')
        assert submit(s,c,bad)['result']!='independent'
        error=s.mistakes(c)[0]
        assert error['available'] and not error['solved'] and error['original']
        assert s.study(c,original=error['id'])['questions'][0]['result']
        retry=s.study(c,mistake=error['id'])['questions'][0]
        v=d.bank.cards[q['id']]
        fresh=d.bank.cards[retry['id']]
        assert fresh.face!=v.face and fresh.target==v.target
        assert submit(s,c,retry)['result']=='independent'
        assert d.status(c)[v.target]['grade']==1
        assert not s.mistakes(c)[0]['solved']
        clk[0]+=timedelta(days=1)
        assert submit(s,c,late)['result']=='independent'
        assert d.bank.cards[late['id']].target not in d.status(c)
        due=next(p for p in s.home(c)['tasks'] if p.get('training') and p['source']=='due')
        assert len(due['items'])==1
        q2=s.study(c,task=due['id'])['questions'][0]
        assert d.bank.cards[q2['id']].face!=fresh.face
        assert submit(s,c,q2)['result']=='independent'
        assert s.mistakes(c)[0]['solved'] and d.status(c)[v.target]['grade']==2
        for i in range(2):
            clk[0]+=timedelta(days=3)
            due=next(p for p in s.home(c)['tasks'] if p.get('training') and p['source']=='due')
            submit(s,c,s.study(c,task=due['id'])['questions'][0])
        assert d.status(c)[v.target]['grade']==3

def test_quota_collision_rollover_and_book_mismatch(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        cfg=config(lane='口诀求积',amount=3,tables=[7])
        first=s.study(c,training=cfg)
        for q in first['questions']:submit(s,c,q)
        assert len(d.status(c))==3
        clk[0]+=timedelta(days=4)
        c.execute("INSERT OR REPLACE INTO meta VALUES('focus:limit','8')")
        due=list(d.queue(c,s.today(),d.eligible(c),{}))
        assert len(due)==3
        others=[v for v in d.options(c,dict(cfg,tables=[8])) if v.face in ('1x8','2x8','3x8','4x8')]
        pins=[due[0].id]+[next(v.id for v in others if v.face==f'{i}x8') for i in range(1,5)]
        task=dict(cfg,mode='mix',amount=5,tables=[7,8],day=s.today(),pins=pins)
        d.assign(c,task)
        tasks=s.home(c)['tasks']
        assert tasks[0]['source']=='parent' and tasks[0]['total']==5
        assert sum(t['total'] for t in tasks if t['source']=='due')==2
        assert sum(t['total'] for t in tasks)==8
        assert d.preview(c,task,True)['planned']==5
        for p in tasks:
            for q in s.study(c,task=p['id'])['questions']:submit(s,c,q)
        assert sum(t['done'] for t in s.home(c)['tasks'])==8
        assert all(d.status(c)[v.target]['grade']==2 for v in due)
        clk[0]+=timedelta(days=7)
        c.execute('INSERT INTO books VALUES(?,?,?,?)',('ma',s.pack['books']['ma']['version'],'different',s.today()))
        assert d.preview(c,dict(cfg,book='ma'))['total']==0
        assert not any(t.get('training')=='times' for t in s.home(c)['tasks'])
        assert all(v.lesson.startswith('mb') for v in d.options(c,config('calc','',mode='mix')))
        c.execute("DELETE FROM books WHERE book='ma'")
        c.execute("UPDATE meta SET value='2' WHERE name='focus:limit'")
        tasks=s.home(c)['tasks']
        assert sum(t['total'] for t in tasks)==2
        assert d.report(c)['waiting']==7
        assert len({d.bank.cards[k].target for t in tasks for k in t['items']})==2

def test_legacy_upgrade_and_restore(family):
    from school.storage import Storage
    from school.learning import Learning
    s,clk=family
    with s.store.connect(write=True) as c:
        lesson=s.bycode['ma0104']
        s.set_position(c,'m',lesson)
        task=s.assign(c,s.today(),lesson,amount=1)
        q=s.study(c,task=task['id'])['questions'][0]
        submit(s,c,q)
        words.sheet(s,c,'ca',['海洋'],s.store.epoch,[])
        for name in ('focus_checks','focus_progress','focus_log','focus_sets'):
            c.execute('DROP TABLE '+name)
        c.execute('PRAGMA user_version=2')
    legacy=s.store.download()
    updated=Learning(Storage(s.store.root,s.pack,s.store.clock))
    assert list((s.store.root/'backups').glob('更新前-*.sqlite3'))
    for i in range(2):
        with updated.store.connect(write=True) as c:
            from school.storage import SCHEMA
            assert c.execute('PRAGMA user_version').fetchone()[0]==SCHEMA
            assert updated.home(c)['tasks'][0]['done']==1
            assert updated.home(c)['stats']['done']==1
            assert not updated.training.status(c)
            assert words.state(updated,c,'ca')['sheet']==['海洋']
            assert not updated.training.report(c)['details']
        if not i:updated.store.restore(legacy)


def test_precise_targets_and_course_credit(family):
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        for term,target in [('二九','2 × 9'),('6x8','6 × 8'),('六八','6 × 8')]:
            cfg=config(lane='口诀求积',search=term)
            assert {v.label for v in d.options(c,cfg)}=={target}
            assert d.preview(c,cfg)['total']==1
        seen=set()
        for topic,lane in [('listen','听词选图'),('vocab','听音辨词'),('vocab','看图说词'),('say','单词跟读')]:
            cfg=config(topic,lane,search='pumpkin',unit='ea04',amount=1)
            q=s.study(c,training=cfg)['questions'][0]
            assert s.lessons[q['lesson']]['unit']=='Unit 4 Autumn'
            v=d.bank.cards[q['id']]
            assert v.target not in seen
            seen.add(v.target)
            assert v.q.get('audio') or v.q.get('solutionClip')
            if topic=='listen':
                assert q['pictures']['南瓜']=='pumpkin'
                assert 'pumpkin' not in str({k:v for k,v in q.items() if k!='pictures'}).lower()
            if q.get('selfRate'):submit(s,c,q,'finish','pass')
            else:submit(s,c,q)
        assert d.report(c)['stats']['independent']==2
        assert len(d.report(c)['checks'])==2
        assert len(d.report(c)['details'])==4
        assert len(s.home(c)['coverage'])>0
        shared=next(v for v in d.bank.topics['sound'] if v.id in s.origins and v.lane=='声调')
        cfg=config('sound','声调',amount=1,mode='mix',pins=[shared.id],day=s.today())
        task=d.assign(c,cfg)
        start=s.study(c,task=task['id'])
        other=s.study(c,lesson=shared.lesson,stage=s.origins[shared.id])
        q=next(q for q in other['questions'] if q['id']==shared.id)
        assert start['questions'][0]['work']==q['work']
        submit(s,c,q)
        assert s.home(c)['tasks'][0]['done']==1
        assert d.report(c)['stats']['done']==5
        assert summary(c,s,s.today())['counts']['completed']==5
        for v in d.bank.cards.values():
            if v.q['kind'] in ('open','speak'):continue
            assert any(w.face!=v.face and (not v.deep or w.deep) for w in d.bank.targets[v.target])
            if v.lane in ('平翘舌','前后鼻音'):
                opts=v.q['options']
                assert len(opts)==2
                assert {ch for ch in opts[0] if ord(ch)>127}=={ch for ch in opts[1] if ord(ch)>127}

def test_last_answer_race_and_exclusions(family):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    s,clk=family
    with s.store.connect(write=True) as c:
        d=prepare(s,c)
        cfg=config(mode='deep',tables=[6],day=s.today(),amount=1)
        task=d.assign(c,cfg)
        for alt in (config(mode='base',tables=[6],amount=1),config(mode='deep',tables=[6],amount=1,ahead=True),
                    config(lane='口诀求积',mode='deep',tables=[6],amount=1)):
            submit(s,c,s.study(c,training=alt)['questions'][0])
        assert s.home(c)['tasks'][0]['done']==0
        q=s.study(c,task=task['id'])['questions'][0]
        again=s.study(c,task=task['id'])['questions'][0]
        assert q==again
        ans=d.bank.cards[q['id']].q['answer']
    ready=Barrier(2)
    def final(item):
        ready.wait(5)
        with s.store.connect(write=True) as c:
            return s.event(c,uuid.uuid4().hex,item['work'],item['revision'],'try',ans)['status']
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(final,[q,again]))==['changed','saved']
    with s.store.connect(write=True) as c:
        assert s.home(c)['tasks'][0]['done']==1
        assert c.execute('SELECT count(*) FROM attempts WHERE work=?',(q['work'],)).fetchone()[0]==1
        assert d.report(c)['stats']['done']==3
        assert summary(c,s,s.today())['counts']['completed']==3

