"""1.1 review coverage, task overlap and independent literacy state."""
import json
from collections import Counter
from test_learning import family
from test_family import submit
from school import words
from school.storage import BASE
from fastapi import HTTPException
import pytest

def test_full_coverage_and_parent_priority(family):
    s,_=family
    with s.store.connect(write=True) as c:
        key=s.bycode['ca0801']
        stage=s.lessons[key]['stages']['practice']
        target=next(i for i,k in enumerate(stage) if s.items[k].get('challenge'))
        p=s.assign(c,s.today(),lesson=key,stage='practice',indices=[target],amount=1)
        start=s.study(c,mix='ca',scope='ca08',mode='mix',limit=10)
        assert start['plan']['items'][0]==p['items'][0]
        assert sum(bool(q.get('challenge')) for q in start['questions'])>=4
        for q in start['questions']:submit(s,c,q)
        assert s.study(c,task=p['id'])['questions'][0]['result']=='independent'
        done=set(start['plan']['items'])
        for mode in ('base','deep'):
            while True:
                try:plan=s.study(c,mix='ca',scope='ca08',mode=mode,limit=15)
                except HTTPException as e:
                    assert '复习完' in e.detail
                    break
                assert 1<=len(plan['questions'])<=15
                for q in plan['questions']:
                    assert q['id'] not in done and bool(q.get('challenge'))==(mode=='deep')
                    submit(s,c,q)
                    done.add(q['id'])
        assert len(done)==70
        assert done=={k for k,v in s.items.items() if v['lesson'].startswith('ca08') and 'answer' in v}
        h=s.home(c)
        assert sum(h['coverage'].values())==sum(h['reviewed'].values())==70
        assert sum(h['deepReviewed'].values())==24
        assert h['stats']['done']==70

def test_challenges(family):
    s,_=family
    groups={k[:4] for k in s.lessons}
    challenge=[q for q in s.items.values() if q.get('challenge')]
    assert len(groups)==63 and {q['lesson'][:4] for q in challenge}==groups
    assert Counter(q['lesson'][:2] for q in challenge)==dict(ca=112,cb=36,ma=129,mb=48,ea=112,eb=48)
    assert sum(len(p) for p in s.pools.values())==3347
    for q in challenge:
        assert q['id'] in s.lessons[q['lesson']]['stages']['practice']
        assert len(s.banks[q['point']])>=2
        if q['kind']=='order':
            assert len(set(q['options']))==len(q['options'])
            assert sorted(q['answer'].split(' → '))==sorted(q['options'])
        assert len(q['hints'])==2 and q['why']

def test_literacy_lists(family):
    s,_=family
    for book,total in [('ca',[460,20,250,239]),('cb',[450,15,250,240])]:
        groups=s.pack['characters'][book]
        assert [sum(len(g[t]) for g in groups) for t in ['read','poly','write','words']]==total
        for g in groups:
            assert g['sounds'].keys()==g['words'].keys()
            assert set(g['examples'])==set(g['cues'].values())
            for k,v in g['cues'].items():assert k[0] in v
            for code in g['codes']:
                qs=[s.items[k] for k in s.lessons[s.bycode[code]]['stages']['practice']]
                assert any(q.get('art',{}).get('values')==list(g['write']) for q in qs)
                for q in qs:
                    if q.get('dictation'):assert all(a['text'] in g['words'] for a in q['audio'])
    assert len(s.pack['papers'])==16
    for u,v in s.pack['papers'].items():
        assert len(v['blanks'])==4 and len(v['questions'])==3
        assert all(term['ch'] not in term['cue'] and '□' in term['cue'] for term in v['blanks'])
    with s.store.connect() as c:
        r=next(g for g in words.state(s,c,'ca')['groups'] if 'ca0801' in g['codes'])
        assert '赞' in r['read'] and '赞' not in r['write'] and '椅' in r['write'] and '椅' not in r['read']
        assert r['read'].keys() & r['write'].keys()==set('接极')
        assert '称赞' not in r['words'] and '椅子' in r['words']

def test_sheet_backup(family):
    s,_=family
    epoch=s.store.epoch
    with s.store.connect(write=True) as c:
        sheet=words.sheet(s,c,'ca',['纸船','风筝','纸船'],epoch,[])
        assert sheet['sheet']==['纸船','风筝']
        for k,v in [('ca0801/read/极',1),('ca0801/write/极',2),('teacher/纸船',1)]:
            marks=words.mark(s,c,'ca',k,v,epoch)
        with pytest.raises(HTTPException):words.mark(s,c,'ca','ca0801/write/赞',1,epoch)
        with pytest.raises(HTTPException):words.sheet(s,c,'ca',['新词'],epoch,[])
        with pytest.raises(HTTPException):words.sheet(s,c,'ca',['x'],epoch,sheet['sheet'])
        assert not words.state(s,c,'cb')['marks']
        assert not s.home(c)['stats']['done']
    backup=s.store.download()
    with s.store.connect(write=True) as c:
        view=words.sheet(s,c,'ca',[],epoch,sheet['sheet'])
        assert 'teacher/纸船' not in view['marks']
    s.store.restore(backup)
    with s.store.connect(write=True) as c:
        view=words.state(s,c,'ca')
        assert view['marks']==marks and view['sheet']==sheet['sheet']
        with pytest.raises(HTTPException):words.mark(s,c,'ca','teacher/纸船',2,epoch)

