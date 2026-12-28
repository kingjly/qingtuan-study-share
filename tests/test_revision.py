from test_learning import family
from test_family import submit,wrongs
from school.reports import summary
from fastapi import HTTPException
import pytest

def test_revision_origin_reopen_and_merge(family):
    s,_=family
    with s.store.connect(write=True) as c:
        keys=[s.bycode[v] for v in ('ca0102','ca0201','ca0302','ca0401','ca0501')]
        s.set_position(c,'c',keys[2])
        for k in keys:
            s.assign(c,s.today(),lesson=k,stage='review',amount=1)
        start=s.study(c,mix='ca',scope='class')
        q=start['questions']
        lessons=[v['lesson'] for v in q]
        assert all(x<=keys[2] for x in lessons)
        assert set(keys[:3]).issubset(set(lessons))
        for v in q[:3]:submit(s,c,v)
        home=s.home(c)
        assert home['resume']['source']=='mix' and home['resume']['done']==3
        assert [t['done'] for t in home['tasks'] if t['source']=='parent']==[1,1,1,0,0]
        again=s.study(c,resume=True)
        assert [x['work'] for x in again['questions']]==[x['work'] for x in q]
        for v in q[3:]:submit(s,c,v)
        next_group=s.study(c,mix='ca',scope='class')
        assert set(next_group['plan']['items']).isdisjoint(start['plan']['items'])
        report=summary(c,s,s.today())
        assert report['counts']['done']==5
        for v in q:
            origin=c.execute("SELECT lesson,caption FROM work WHERE id=?",(v['work'],)).fetchone()
            assert list(origin)==[v['lesson'],s.lessons[v['lesson']]['title']]
        assert sum(s.home(c)['reviewed'].values())==5
        s.set_position(c,'c',keys[0])
        assert not s.home(c)['resume']
        group=s.study(c,mix='ca',scope='book')
        assert set(keys[3:]).issubset({q['lesson'] for q in group['questions']})
        assert s.positions(c)['c']['lesson']==keys[0]

def test_each_book_and_unit(family):
    s,_=family
    with s.store.connect(write=True) as c:
        for book in s.pack['books']:
            with pytest.raises(HTTPException):s.study(c,mix=book,scope='class')
            sections=set(k[:4] for k in s.lessons if k[:2]==book)
            for scope in ['book',*sections]:
                a=s.study(c,mix=book,scope=scope)
                b=s.study(c,mix=book,scope=scope)
                assert a==b
                assert len(a['questions'])==5
                assert all(q['lesson'].startswith(scope if scope!='book' else book) for q in a['questions'])
                for q in a['questions']:assert 'answer' in s.items[q['id']]
        with pytest.raises(HTTPException):s.study(c,mix='ca',scope='eb01')
        with pytest.raises(HTTPException):s.study(c,mix='nonsense')
        unit=s.study(c,mix='ea',scope='ea04')
        for q in unit['questions']:submit(s,c,q)
        next_set=s.study(c,mix='ea',scope='ea04')
        for q in next_set['questions']:submit(s,c,q)
        bank={q['id'] for q in s.items.values() if q['lesson'].startswith('ea04') and 'answer' in q}
        seen={q['id'] for q in unit['questions']+next_set['questions']}
        assert len(seen)==10
        while seen!=bank:
            remaining=s.study(c,mix='ea',scope='ea04')['questions']
            assert len(remaining)==min(len(bank-seen),5)
            for q in remaining:
                assert q['id'] in bank-seen
                seen.add(q['id'])
                submit(s,c,q)
        with pytest.raises(HTTPException):s.study(c,mix='ea',scope='ea04')

