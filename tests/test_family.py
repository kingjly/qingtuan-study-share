from datetime import timedelta
from itertools import count
from concurrent.futures import ThreadPoolExecutor
from test_learning import family
from fastapi import HTTPException
import pytest
from school.reports import summary,detail

ids=count(1)
def submit(s,c,q,answer=None,how='try',**opts):
    if how=='try' and answer is None:answer=s.items[q['id']]['answer']
    return s.event(c,id='event-same-home-'+str(next(ids)),work=q['work'],revision=q['revision'],
                   how=how,answer=answer or '',**opts)['question']

def wrongs(s,q):return [a for a in q['options'] if a!=s.items[q['id']]['answer']]

@pytest.mark.parametrize('first',[True,False])
def test_overlap(family,first):
    s,time=family
    lesson=s.bycode['ma0901']
    with s.store.connect(write=True) as c:
        s.set_position(c,'m',lesson)
        params=dict(day=s.today(),lesson=lesson,amount=5)
        if first:s.assign(c,**params)
        free=s.study(c,lesson=lesson)
        for q in free['questions'][:3]:submit(s,c,q)
        if not first:s.assign(c,**params)
        h=s.home(c)
        main=h['tasks'][0]
        assert main['source']=='parent' and main['done']==3 and main['total']==5
        assert len(h['tasks'])==3
        remaining=s.study(c,task=main['id'])['questions']
        assert len([q for q in remaining if not q['result']])==2
        s.assign(c,**params) # same assignment again, without requesting a new cycle
        assert len(s.home(c)['tasks'])==3
        extra=s.assign(c,**params,repeat=True)
        assert extra['cycle']==1
        assert all(not q['result'] for q in s.study(c,task=extra['id'])['questions'])
        assert summary(c,s,s.today())['counts']['attempts']==3
        assert len(s.home(c)['tasks'])==4

def test_graduated_help_and_weekend(family):
    s,clock=family
    sunday=s.today()
    assert clock[0].weekday()==6
    with s.store.connect(write=True) as c:
        s.set_position(c,'m',s.bycode['ma0901'])
        group=s.study(c,lesson=s.bycode['ma0901'])['questions']
        q=group[0]
        for n,answer in enumerate(('2 盒，剩 6 个','4 盒，剩 0 个'),1):
            clock[0]+=timedelta(minutes=1)
            q=submit(s,c,q,answer)
            assert q['level']==n and not q.get('why')
        q=submit(s,c,q)
        for v in group[1:]:submit(s,c,v)
        report=summary(c,s,sunday,True)
        expected=dict(done=5,independent=4,helped=1,corrected=0,mistakes=1,attempts=7,pending=1,supported=1)
        assert all(report['counts'][k]==v for k,v in expected.items()),report['counts']
        assert report['start']=='2026-12-21' and report['end']==sunday
        assert report['days'][-1]['counts']==report['counts']
        assert len(report['subjects']['m']['points'][0]['records'])==5
        r=detail(c,s,q['work'])
        assert [t['help'] for t in r['attempts']]==[0,1,2]
        assert [t['reason'] for t in r['guidance']]==['miss','miss']
        assert len(r['question']['hints'])==2 and r['similar']
        monday=(clock[0]+timedelta(days=1)).date().isoformat()
        task=s.assign(c,day=monday,similar=q['work'])
        assert not s.scheduled(c,sunday,True)
        clock[0]+=timedelta(days=1)
        assert s.home(c)['tasks'][0]['id']==task['id']
        v=s.study(c,task=task['id'])['questions'][0]
        assert v['id']!=q['id'] and v['point']==q['point']
        submit(s,c,v)
        after=summary(c,s,sunday,True)
        assert {k:v for k,v in report.items() if k!='today'}=={k:v for k,v in after.items() if k!='today'}
        now=summary(c,s,monday,True)
        assert now['previous']==report['counts']
        assert now['counts']['independent']==now['counts']['done']==now['counts']['recovered']==1
        assert now['subjects']['m']['points'][0]['previous']['helped']==1
        assert detail(c,s,q['work'])['mistake']['solved_by']==v['work']
        assert detail(c,s,v['work'])['related'][0]['id']==q['work']

def test_across_midnight(family):
    s,clock=family
    clock[0]=clock[0].replace(hour=23,minute=59,second=59)
    day=s.today()
    with s.store.connect(write=True) as c:
        q=s.study(c,lesson=s.bycode['ma0901'])['questions'][0]
        q=submit(s,c,q,wrongs(s,q)[0])
        before=summary(c,s,day,True)
        assert before['counts']['done']==0 and before['counts']['attempts']==1
        clock[0]+=timedelta(seconds=2)
        assert s.study(c,original=q['work'])['questions'][0]['revision']==q['revision']
        assert s.study(c,resume=True)['questions'][0]['revision']==q['revision']
        submit(s,c,q)
        monday=summary(c,s,s.today(),True)
        assert monday['counts']['helped']==monday['counts']['attempts']==1 and not monday['counts']['mistakes']
        assert monday['previous']==before['counts']
        assert summary(c,s,day)['subjects']==before['subjects']

def test_self_service_and_explicit_help(family):
    s,clock=family
    with s.store.connect(write=True) as c:
        p=s.study(c,lesson=s.bycode['ca0302'],stage='preview')['questions']
        for q in p:submit(s,c,q,how='finish')
        a,b,d=s.study(c,lesson=s.bycode['ca0302'])['questions'][:3]
        a=submit(s,c,a,wrongs(s,a)[0],solo=True)
        assert not a['level']
        assert submit(s,c,a)['result']=='corrected'
        for i in range(1,4):
            b=submit(s,c,b,how='help')
            if i<3:assert not b.get('answer')
        assert b['level']==3 and b['why']
        assert submit(s,c,b,how='finish')['result']=='explained'
        assert detail(c,s,b['work'])['similar']
        d=submit(s,c,d,how='help')
        assert submit(s,c,d)['result']=='helped'
        r=summary(c,s,s.today())
        assert all(r['counts'][k]==1 for k in ['speak','open','corrected','helped','explained','mistakes'])
        assert r['counts']['completed']==5 and r['counts']['done']==3 and r['counts']['attempts']==3
        assert not r['counts']['independent']
        assert not r['previous']['completed']

def test_positions_do_not_follow_free_browsing(family):
    s,clock=family
    with s.store.connect(write=True) as c:
        current={sub:s.bycode[id] for sub,id in zip('cme',['ca0302','ma0801','ea0401'])}
        for subject,key in current.items():s.set_position(c,subject,key)
        assert s.home(c)['positions']==current
        assert set(s.home(c)['upcoming'])==set('cme')
        # A later course attempted freely cannot be auto-assigned as a correction.
        q=s.study(c,lesson=s.bycode['ma0901'])['questions'][0]
        submit(s,c,q,wrongs(s,q)[0])
        clock[0]+=timedelta(days=1)
        h=s.home(c)
        assert h['positions']==current
        assert [t['lesson'] for t in h['tasks']]==list(current.values())
        s.set_position(c,'m',s.bycode['ma0901'])
        h=s.home(c)
        assert h['tasks'][0]['source']=='due'
        assert h['tasks'][0]['items'][0]!=q['id']
        assert all(h['positions'][k]==current[k] for k in 'ce')
        c.execute("INSERT INTO books VALUES('ea',?,'different',?)",(s.pack['books']['ea']['version'],s.now()))
        s.set_position(c,'e','')
        assert not any(t['lesson'].startswith('ea') for t in s.home(c)['tasks'])
        with pytest.raises(HTTPException):s.set_position(c,'e',current['e'])

def test_two_devices(family):
    s,clock=family
    with s.store.connect(write=True) as c:
        q=s.study(c,lesson=s.bycode['ma0901'])['questions'][0]
    def finish(device_id):
        with s.store.connect(write=True) as c:
            return s.event(c,id='device-'+str(device_id),work=q['work'],revision=0,how='try',
                           answer=s.items[q['id']]['answer'])['status']
    with ThreadPoolExecutor(4) as ex:
        values=list(ex.map(finish,range(4)))
    assert values.count('saved')==1 and values.count('changed')==3
    with s.store.connect() as c:
        counts=summary(c,s,s.today())['counts']
        assert counts['attempts']==counts['done']==1

