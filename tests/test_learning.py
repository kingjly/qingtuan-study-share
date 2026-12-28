from datetime import datetime,timedelta
from pathlib import Path
import json
import pytest
from fastapi import HTTPException
from school.storage import Storage,BASE,CN_TIME
from school.learning import Learning

@pytest.fixture
def family(tmp_path):
    stamp=[datetime(2026,12,27,15,0,tzinfo=CN_TIME)]
    store=Storage(tmp_path,json.loads((BASE/'content/courses.json').read_text('utf-8')),lambda:stamp[0])
    return Learning(store),stamp

def test_first_steps(family):
    s,_=family
    with s.store.connect(write=True) as c:
        h=s.home(c)
        assert len(h['tasks'])==3
        task=next(t for t in h['tasks'] if t['lesson'].startswith('ma09'))
        q=s.study(c,task=task['id'])['questions'][0]
        assert not q.get('answer')
        def tryit(n,q,answer):
            return s.event(c,id=f't{n}',work=q['work'],revision=q['revision'],how='try',answer=answer)
        r=tryit(1,q,"2 盒，剩 6 个")
        assert tryit(1,q,"2 盒，剩 6 个")['status']=='replayed'
        assert tryit('also',q,"2 盒，剩 6 个")['status']=='changed'
        q=r['question']
        assert q['level']==1 and not q.get('why')
        q=tryit(2,q,"4 盒，剩 0 个")['question']
        assert q['level']==2 and q['art']['values'][-1]==2 and not q.get('answer')
        q=tryit(3,q,"3 盒，剩 2 个")['question']
        assert q['result']=='helped'
        assert len(s.mistakes(c))==1 and s.home(c)['resume']['done']==1
        assert c.execute('select count(*) from attempts').fetchone()[0]==3
    with s.store.connect() as c:
        assert s.study(c,resume=True)['questions'][0]['tries']==3
        v=s.study(c,mistake=q['work'])['questions'][0]
        assert v['id']!=q['id'] and v['skill']==q['skill']
        tryit(4,v,s.items[v['id']]['answer'])
        assert s.mistakes(c)[0]['solved']

def test_listening_mistake_does_not_show_word_before_finish(family):
    s,_=family
    with s.store.connect(write=True) as c:
        q=s.study(c,lesson=s.bycode['ea0401'])['questions'][0]
        assert q['listen']
        good=s.items[q['id']]['answer']
        wrong=next(o for o in q['options'] if o!=good)
        q=s.event(c,id='english1',work=q['work'],revision=0,how='try',answer=wrong)['question']
        item=s.mistakes(c)[0]
        assert item['audio']==q['audio'] and not item['audio'][0].get('text')
        assert item['skill']==q['skill'] and ' · ' not in item['skill']
        assert not item['why']
        s.event(c,id='english2',work=q['work'],revision=q['revision'],how='try',answer=good)
        finished=s.mistakes(c)[0]
        assert finished['audio'][0]['text'] and finished['why']

