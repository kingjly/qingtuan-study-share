"""A populated household backup restores in another directory, retaining historical course versions."""
import sqlite3
from contextlib import closing
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import pytest
from fastapi import HTTPException
from school.learning import Learning
from school.storage import Storage,CN_TIME,APP,SCHEMA,BASE
from school.reports import summary,detail
from school.web import create_app
from test_access import device

def clock():return datetime(2026,12,26,17,30,42,tzinfo=CN_TIME)
def setup(path,pin='test-pin'):
    app=create_app(path,clock=clock)
    c=device(app)
    assert c.get('/api/gate').is_success
    assert c.post('/api/unlock',json=dict(action='setup',pin=pin)).is_success
    return c,app.state.study
def populate(path):
    c,s=setup(path)
    keys=['ca0302','ma0901','eb0101']
    for i,code in enumerate(keys):
        assert c.post('/api/parent/book',json=dict(book=code[:2],status='match')).is_success
        assert c.post('/api/parent/position',json=dict(subject=code[0],lesson=s.bycode[code])).is_success
        assert c.post('/api/parent/tasks',json=dict(lesson=s.bycode[code],amount=5,day=s.today(),note='复习')).is_success
    planned=c.get('/api/home').json()['tasks']
    assert len(planned)==3
    ids=[]
    def do(q,how='try',answer=None):
        x=c.post('/api/event',json={'work':q['work'],'id':f"attempt-{q['work']}-{q['revision']}",
            'how':how,'answer':answer if answer else s.items[q['id']].get('answer',''),'revision':q['revision']})
        assert x.is_success,x.text
        return x.json()['question']
    for t in planned:
        q=c.post('/api/study',json=dict(task=t['id'])).json()['questions'][0]
        ids.append(q['work'])
        q=do(q,answer=next(o for o in q['options'] if o!=s.items[q['id']]['answer']))
        assert do(q)['result']=='helped'
    read=c.post('/api/study',json=dict(lesson=s.bycode['ca0302'],stage='preview')).json()['questions'][0]
    do(read,'finish')
    assert c.post('/api/parent/check',json={'work':read['work'],'verdict':'again'}).is_success
    ids.append(read['work'])
    assert c.post('/api/parent/tasks',json=dict(day='2026-12-27',similar=ids[1])).is_success
    return s,ids

def dump(s,ids):
    with s.store.connect(write=True) as c:
        return dict(positions=s.positions(c),mistakes=s.mistakes(c),today=s.home(c),
             tomorrow=s.scheduled(c,'2026-12-27',True),report=summary(c,s,s.today(),True),
             history=[detail(c,s,i) for i in ids],
             books=c.execute('select * from books order by book').fetchall(),
             versions=c.execute('select * from versions order by version').fetchall())

def test_all_restore(tmp_path):
    original,ids=populate(tmp_path/'原电脑')
    before=dump(original,ids)
    assert before['report']['counts']['again']==1 and before['report']['counts']['mistakes']==3
    backup=original.store.download()
    with original.store.connect(write=True) as c:
        original.set_position(c,'m','')
        c.execute("DELETE FROM tasks WHERE source='parent'")
    after=dump(original,ids)
    assert before['positions']!=after['positions'] and not after['tomorrow']
    old=original.store.restore(backup)
    assert dump(original,ids)==before
    with closing(sqlite3.connect(original.store.root/'backups'/old)) as db:
        assert not db.execute("select * from tasks where source='parent'").fetchall()
        assert len(db.execute("select * from positions").fetchall())==2
    c,second=setup(tmp_path/'另一台电脑','other-PIN')
    response=c.post('/api/parent/restore',content=backup,headers={'x-confirm':'restore'})
    assert response.is_success,response.text
    assert dump(second,ids)==before
    c.post('/api/lock')
    assert c.post('/api/unlock',json=dict(pin='test-pin')).status_code==403
    assert c.post('/api/unlock',json=dict(pin='other-PIN')).is_success
    restarted=Learning(Storage(second.store.root,second.pack,clock))
    assert dump(restarted,ids)==before

def test_damaged_backup_never_replaces_good_db(tmp_path):
    s,ids=populate(tmp_path/'family')
    good=s.store.download()
    file=tmp_path/'bad.sqlite3'
    def damaged(sql):
        file.write_bytes(good)
        with closing(sqlite3.connect(file)) as c:
            c.executescript(sql)
            c.commit()
        return file.read_bytes()
    for bad in (b'',b'not-sqlite',good[:1500],damaged('PRAGMA user_version=999'),damaged('PRAGMA application_id=0'),
                damaged('DROP TABLE positions'),damaged("UPDATE work SET snapshot='{}'"),
                damaged("UPDATE tasks SET items='['"),damaged("DELETE FROM work")):
        with pytest.raises(HTTPException) as e:s.store.restore(bad)
        assert e.value.status_code==400
        assert s.store.download()==good
    assert not (s.store.root/'backups').exists()

def test_revised_book_and_migration(tmp_path):
    s,ids=populate(tmp_path/'home')
    v1=s.store.download()
    old_report=dump(s,ids)
    raw=deepcopy(s.pack)
    raw['books']['eb']['version']='test-only-ten-unit'
    old=s.bycode['eb0101']
    new='eb0101-301ddf558f'
    revised=raw['lessons'].pop(old)
    revised.update(title='Unit 1 A new term',unit='Unit 1 A new term',edition=raw['books']['eb']['version'],id=new)
    for item in list(raw['items']):
        if raw['items'][item]['lesson']!=old:continue
        q=raw['items'].pop(item)
        ident='new'+item
        q.update(lesson=new,id=ident,point=q['point'].replace(old,new))
        raw['items'][ident]=q
        for items in [*revised['stages'].values(),revised['variants']]:
            if item in items:items[items.index(item)]=ident
    raw['lessons'][new]=revised
    upgraded=Learning(Storage(s.store.root,raw,clock))
    assert s.version!=upgraded.version
    assert len(list((s.store.root/'backups').glob('更新前*')))==1
    for round_id in range(2):
        with upgraded.store.connect(write=True) as c:
            pos=upgraded.positions(c)
            assert pos['e']['lesson']==old and old not in upgraded.lessons
            home=upgraded.home(c)
            assert 'e' not in home['upcoming']
            assert not any(t['lesson'].startswith('e') for t in home['tasks'])
            plans=upgraded.display_plans(c,upgraded.scheduled(c,upgraded.today(),True),False)
            assert any(t.get('missing') and t['lesson']==old for t in plans)
            archived=detail(c,upgraded,ids[2])
            assert archived['archived'] and archived['question']==old_report['history'][2]['question']
            assert summary(c,upgraded,s.today(),True)['counts']==old_report['report']['counts']
            assert len(c.execute('SELECT version FROM versions').fetchall())==2
            upgraded.set_position(c,'e',new)
            a=upgraded.study(c,lesson=new)
            assert not any(q['result'] or q['tries'] for q in a['questions'])
        if not round_id:upgraded.store.restore(v1)
    # Reconstruct a schema-1 store. Version 2 moved hints and past spot-checks to separate tables.
    previous=tmp_path/'schema-1'
    previous.mkdir()
    file=previous/'study.sqlite3'
    file.write_bytes(v1)
    with closing(sqlite3.connect(file)) as c:
        c.executescript("DROP TABLE guidance; DROP TABLE check_history; PRAGMA user_version=1;")
    legacy=file.read_bytes()
    modern=Storage(previous,s.pack,clock)
    for round_id in range(2):
        with modern.connect() as c:
            assert c.execute('pragma user_version').fetchone()[0]==SCHEMA
            assert c.execute("select count(*) from check_history").fetchone()[0]==1
            assert c.execute("select count(*) from guidance where reason='legacy'").fetchone()[0]==3
        if not round_id:modern.restore(legacy)

