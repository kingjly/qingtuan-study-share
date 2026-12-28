"""1.5 integration. Every transport uses synthetic data and a temporary store."""
import base64
import io
import uuid

from PIL import Image,ImageDraw
import pytest

from school.storage import one
from test_tutor import Home,ok

@pytest.fixture()
def h(tmp_path,monkeypatch):
    home=Home(tmp_path,monkeypatch)
    yield home
    home.t.pool.shutdown()
    home.host.close()
    home.child.close()

def start(h,**params):
    return ok(h.child.post('/api/study',json=params))

def ref(q):
    return dict(work=q['work'],revision=q['revision'])

def mark(h,q,answer):
    return h.invoke('event',h.child,id=uuid.uuid4().hex,**ref(q),how='try',answer=answer)['question']

def actual(h,q):
    with h.s.store.connect() as c:
        return h.s.question(c,q['work'])

def ink():
    img=Image.new('RGB',(120,110),'white')
    ImageDraw.Draw(img).line((20,90,50,20,80,90),'black',5)
    buf=io.BytesIO();img.save(buf,'PNG')
    return base64.b64encode(buf.getvalue()).decode('ascii')

def test_quiz_resume_atomic_and_no_early_feedback(h):
    a=start(h,mix='ma',quiz=True,limit=5)
    quiz=a['plan']['quiz']
    first=a['questions'][0]
    assert h.child.get('/api/toolbox').status_code==423
    assert h.child.get('/api/literacy/ca').status_code==423
    assert h.child.get('/api/mistakes').status_code==423
    assert h.child.post('/api/study',json={'mix':'mb'}).status_code==423
    assert h.post('event',h.child,id='1'*13,how='help',**ref(first)).status_code==423
    assert h.post('quiz/submit',quiz=quiz).status_code==400
    assert h.post('assist/dialogue',**ref(first),conversation='a'*12,request='b'*12,text='告诉我').status_code==423
    assert h.post('quiz/save',work=first['work'],quiz=quiz,answer='??').status_code==400
    for q in a['questions']:
        assert not q.get('hint') and not q.get('answer') and not q.get('why')
        expected=h.s.items[q['id']]['answer']
        result=h.invoke('quiz/save',h.child,quiz=quiz,work=q['work'],answer=expected)
        assert 'correct' not in result
    other=ok(h.host.post('/api/study',json=dict(resume=True)))
    assert other['questions'][0]['quizDraft']==h.s.items[first['id']]['answer']
    assert all(v['tries']==0 for v in other['questions'])
    assert all('why' not in v for v in other['questions'])
    with h.s.store.connect() as c:assert c.execute('SELECT count(*) FROM attempts').fetchone()[0]==0
    reply=h.invoke('quiz/submit',quiz=quiz)
    assert all(q['result']=='independent' and q['why'] for q in reply['questions'])
    assert h.invoke('quiz/submit',quiz=quiz)==reply
    assert h.child.get('/api/toolbox').status_code==200
    with h.s.store.connect() as c:assert c.execute('SELECT count(*) FROM attempts').fetchone()[0]==len(a['questions'])

def test_quiz_wrong_and_abandon(h):
    a=start(h,mix='ca',quiz=True)
    quiz=a['plan']['quiz']
    assert h.invoke('quiz/submit',quiz=quiz,abandon=True)['abandoned']
    a=start(h,mix='ma',quiz=True)
    wrong=False
    for q in a['questions']:
        answer=h.s.items[q['id']]['answer']
        if not wrong and q['kind'] in ('number','choice'):
            answer='99999' if q['kind']=='number' else next(v for v in q['options'] if v!=answer)
            wrong=True
        h.invoke('quiz/save',quiz=a['plan']['quiz'],work=q['work'],answer=answer)
    assert wrong
    done=h.invoke('quiz/submit',quiz=a['plan']['quiz'])
    assert len([v for v in done['questions'] if v['result']=='explained'])==1
    assert len(ok(h.child.get('/api/mistakes')))==1

def test_lookup_decline_and_help_state(h):
    q=start(h,mix='ma')['questions'][0]
    assert h.child.get('/api/toolbox').status_code==423
    assert h.invoke('assist/lookup',query='没',**ref(q))=={'confirm':True}
    assert actual(h,q)['level']==0
    assert h.post('assist/lookup',query='不存在的无关词',**ref(q)).status_code==404
    r=h.invoke('assist/lookup',query='没有',confirm=True,**ref(q))
    assert 'méi' in r['card']['text'] and r['question']['level']==1
    assert h.post('assist/lookup',query='没',confirm=True,**ref(q)).status_code==409
    again=h.invoke('assist/lookup',query='6×7',confirm=True,**ref(r['question']))
    assert again['question']['level']==1
    done=mark(h,again['question'],h.s.items[q['id']]['answer'])
    assert done['result']=='helped'
    detail=ok(h.host.get('/api/parent/record/'+q['work']))
    assert detail['assist']['lookup']['count']==2 and len(detail['guidance'])==1
    assert '没有' not in str(detail['assist'])

def test_silence_and_cloud_restricted(h):
    h.setup()
    p=h.profile()
    assert not any(p[k] for k in ('handwriting','transcribe','dialogue','speak'))
    h.control('set',enabled=True,transcribe=True,handwriting=True,speak=True,dialogue=True)
    assert h.post('assist/recognize',data=ink(),consent=False).status_code==403
    assert h.post('assist/transcribe',h.child,data=ink(),consent=True).status_code==403
    assert h.post('assist/transcribe',data=ink(),consent=True).status_code==400
    h.answer=lambda *a:'{"text":"公圆","clear":true}'
    assert h.invoke('assist/recognize',data=ink(),consent=True)['text']=='公圆'
    assert h.profile()['used']==5
    h.control('pause')
    assert h.post('assist/recognize',data=ink(),consent=True).status_code==403
    assert h.profile()['used']==5

def test_chat_is_per_question_private_and_bounded(h,monkeypatch):
    h.setup()
    h.control('set',enabled=True,dialogue=True,speak=True)
    qs=start(h,mix='ma')['questions']
    q=qs[0]
    d=dict(conversation=uuid.uuid4().hex,request=uuid.uuid4().hex,cloud=True,text='我有一个想法')
    h.answer=lambda *a:'{"reply":"先找一找条件，哪一句有用？"}'
    out=h.invoke('assist/dialogue',h.child,**d,**ref(q))
    assert out['question']['level']==1 and out['ticket'] and out['cloud']
    assert h.post('assist/speak',ticket=out['ticket'],**ref(out['question'])).status_code==409
    monkeypatch.setattr('school.media_ai._speech',lambda *a:b'ID3'+b'0'*900)
    audio=h.invoke('assist/speak',h.child,ticket=out['ticket'],**ref(out['question']))['audio']
    assert audio and h.invoke('assist/speak',h.child,ticket=out['ticket'],**ref(out['question']))['audio']==audio
    d.update(text='再说一遍',request=uuid.uuid4().hex)
    other=h.invoke('assist/dialogue',h.child,**d,**ref(out['question']))
    assert '我有一个想法' in h.log[-1][1] and other['question']['level']==1
    assert '我有一个想法'.encode() not in h.s.store.download()
    h.invoke('assist/dialogue',h.child,**d,**ref(qs[1]))
    assert '我有一个想法' not in h.log[-1][1]
    assert h.profile()['used']==8

def test_dictation_hidden_until_submission_and_local_ink(h):
    q=start(h,training=dict(topic='write',lane='词语听写',search='海洋',amount=1,ahead=True))['questions'][0]
    assert q['paper'] and '海洋' not in str(q)
    assert h.child.get('/api/toolbox').status_code==423
    assert h.child.get('/api/training/reveal/'+q['work']).status_code==423
    assert h.post('assist/lookup',query='海洋',confirm=True,**ref(q)).status_code==423
    assert h.post('assist/dialogue',conversation='a'*12,request='b'*12,text='怎么写',**ref(q)).status_code==423
    assert h.post('assist/keep',consent=False,data=ink(),**ref(q)).status_code==403
    h.invoke('assist/keep',h.child,consent=True,data=ink(),**ref(q))
    assert h.child.get('/api/parent/ink').status_code==403
    items=ok(h.host.get('/api/parent/ink'))
    assert len(items)==1 and items[0]['work']==q['work']
    img=ok(h.host.get('/api/parent/ink/'+q['work']))['image']
    assert base64.b64decode(img) not in h.s.store.download()
    assert '海洋' in h.invoke('assist/paper',**ref(q))['why']
    assert h.child.get('/api/toolbox').is_success
    h.invoke('parent/ink/clear',**ref(q))
    assert not ok(h.host.get('/api/parent/ink'))

def test_old_restore_and_cancelled_lookup(h):
    a=start(h,mix='ma')
    q=a['questions'][0]
    backup=h.s.store.download()
    h.invoke('assist/lookup',query='pumpkin',**ref(q))
    done=mark(h,q,h.s.items[q['id']]['answer'])
    assert done['result']=='independent'
    h.s.store.restore(backup)
    assert h.post('assist/lookup',query='没',**ref(q)).status_code==410
    assert actual(h,q)['revision']==0

