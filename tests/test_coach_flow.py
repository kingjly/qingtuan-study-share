"""App-level tests for 1.4.1. The provider transport is always replaced by the Home fixture."""
import json,uuid
from datetime import timedelta
from test_tutor import h,ok,ref,result,calc
from school.router import FLASH
from school.tutor_content import Item

def visible(items):
    return [{k:v for k,v in it.items() if k in Item.model_fields} for it in items]

def test_media_and_scope_to_task(h):
    lesson=h.s.bycode['ea0401']
    opts=dict(lesson=lesson,topic='listen',scope='unit',amount=2,day=h.day,seed=uuid.uuid4().hex)
    assert h.post('parent/tutor/preview',h.child,**opts).status_code==403
    f=h.invoke('parent/tutor/preview',**opts)
    assert f['available'] and f['blocked']
    assert h.post('parent/tutor/generate',cloud=True,**opts).is_error
    d=h.doc(h.invoke('parent/tutor/generate',**opts))
    a=d['data']['items'][0]
    assert a['src'] and a['figure'].startswith('题库原件')
    t=h.publish(d,lesson=lesson,topic='listen')
    task=next(x for x in ok(h.host.get('/api/home'))['tasks'] if x['id']==t['task'])
    assert task['tutorDoc']==d['id'] and task['tutorOrigin']=='本地组题'
    q=ok(h.child.post('/api/study',json=dict(task=task['id'])))['questions'][0]
    assert q['id']==a['src'] and q['audio'] and 'answer' not in q and 'text' not in q['audio'][0]
    assert h.invoke('parent/tutor/preview',**opts)['planned']==len(d['data']['items'])
    ok(h.host.delete('/api/parent/tasks/'+task['id']))
    assert h.doc(d)['cancelled'] and not h.log

def test_parent_rechecks_an_equivalent_answer(h):
    h.setup()
    h.answer=lambda m,p,pic:result(dict(num='1',prompt='写一个和开心意思相近的词',read='难过')) if pic else result(dict(num='1',answer='高兴',why='近义词'))
    d=h.wait(h.analyze(h.photo()))
    d['data']['items'][0]['review']='错'
    lesson=h.s.ordered['c'][0]
    h.publish(d,topic='phrase',lesson=lesson)
    d=h.doc(d)
    confirmed=d['data']['items'][0]['confirmedAt']
    prepared=ok(h.host.get('/api/parent/tutor/prepare',params=dict(source=d['id'],index=0)))
    assert prepared['lesson']==lesson and prepared['source']==d['id']
    assert not h.invoke('tutor/fix',h.child,**ref(d),num='1',read='快乐')['ok']
    d=h.doc(d)
    assert h.post('tutor/check-fix',h.child,**ref(d),num='1',read='高兴').is_error
    h.invoke('tutor/check-fix',h.child,**ref(d),num='1',read='快乐')
    assert h.profile()['docs'][0]['requested']==1
    d=h.doc(d)
    params=dict(items=visible(d['data']['items']),lesson=lesson,topic='phrase')
    assert h.desk()['errors'][0]['needsReview']
    assert h.post('parent/tutor/publish',h.child,**ref(d),**params,checked=True,complete=True,accept=['1']).status_code==403
    h.publish(d,**params,accept=['1'])
    latest=h.doc(d)['data']['items'][0]
    assert latest['read']=='难过' and latest['attempts'][-1]['parent']=='通过'
    assert latest['confirmedAt']==confirmed and h.profile()['docs'][0]['requested']==0
    assert not h.desk()['errors'] and h.desk()['archive'][0]['response']=='快乐'
    assert not ok(h.host.get('/api/home'))['stats']['done']
    assert len(h.log)==6

def test_hint_context_recall_and_prompt_privacy(h):
    h.setup()
    h.answer=lambda *a:result(calc())
    d=h.generate(topic='calc',lesson=h.s.bycode['ma0703'])
    q=h.enter(d)[0]
    q=h.event(q,answer='53')
    work=q['work']
    url='/api/tutor/context/'+work
    assert not ok(h.child.get(url))['history']
    h.answer=lambda *a:'{"tip":"先从个位想一想。"}'
    kw=dict(mode='explain',work=work,revision=q['revision'],level=1)
    a=h.wait(h.ask(**kw),'ready')
    assert h.ask(**kw)['id']==a['id']
    v=ok(h.child.get(url))
    assert len(v['history'])==1 and v['history'][0]['answer']=='53'
    prompt=h.log[-1][1]
    assert '学习目标' in prompt and '本题最近的错误尝试' in prompt and '53' in prompt
    assert work not in prompt and h.epoch not in prompt and h.pair not in prompt
    prepared=ok(h.host.get('/api/parent/tutor/prepare',params=dict(work=work)))
    assert prepared['topic']=='calc' and prepared['ref']==work
    assert h.child.get('/api/parent/tutor/prepare',params=dict(work=work)).status_code==403
    q=h.event(q,answer='63')
    assert q['result']=='helped' and q['hasCoach']
    h.answer=lambda *a:'{"tip":"你刚才漏算了进位，现在已改对。"}'
    h.wait(h.ask(**(kw|dict(level=3,revision=q['revision']))),'ready')
    assert '53' in h.log[-1][1] and '这次已改对' in h.log[-1][1] and '先从个位想一想' in h.log[-1][1]
    h.control('pause')
    v=ok(h.child.get(url))
    assert not v['available'] and [t['level'] for t in v['history']]==[1,3]

def test_open_example_hidden_and_parent_verdict(h):
    h.setup()
    ex=next(q for q in h.s.items.values() if q.get('samples') and q.get('kind')=='open')
    activity=ok(h.child.post('/api/study',json=dict(lesson=ex['lesson'],stage=h.s.origins[ex['id']])))
    q=next(q for q in activity['questions'] if q['id']==ex['id'])
    assert q['selfRate'] and not {'model','samples','solutionClip'}.intersection(q)
    shown=ok(h.child.get('/api/training/reveal/'+q['work']))
    assert shown['clip']['lang']=='en' and shown['model']==ex['model']
    h.answer=lambda *a:'{"decision":"符合要求","point":"说清了人物","tip":"试着读两遍。"}'
    d=h.wait(h.ask(mode='judge',work=q['work'],revision=0,answer='姓名：测试同学，电话：13800000000，Hello!'),'ready')
    assert '13800000000' not in h.log[-1][1] and '测试同学' not in h.log[-1][1]
    d['data']['items'][0]['review']='错'
    h.publish(d,lesson=ex['lesson'],topic='dialog')
    shown=ok(h.child.get('/api/tutor/context/'+q['work']))['history'][0]
    assert '家长' in shown['decision'] and '符合要求' not in str(shown)
    assert ok(h.child.get('/api/tutor/result/'+d['id']))['decision']==shown['decision']

def test_no_stale_classroom_publish(h):
    d=h.generate(False,3)
    ok(h.host.post('/api/parent/position',json={'subject':'m','lesson':h.lesson}))
    r=h.post('parent/tutor/publish',**ref(d),items=d['data']['items'],day=h.day,lesson=h.lesson,topic='times',checked=True)
    assert r.status_code==400 and '进度' in r.text
    assert not h.log


def test_keep_date_subject_and_lanes_when_going_from_draft_to_task(h):
    lesson=h.s.bycode['ma0901']
    opts=dict(lesson=lesson,topic='times',scope='topic',lane='补因数',tables=[6,7],amount=5,day=h.day,seed=uuid.uuid4().hex)
    preview=h.invoke('parent/tutor/preview',**opts)
    draft=h.doc(h.invoke('parent/tutor/generate',**opts))
    rows=draft['data']['items']
    assert len(rows)==preview['available']==5
    assert preview['skills']==list(dict.fromkeys(r['tag'] for r in rows))[:3]
    assert '6、7 的口诀' in draft['data']['title'] and '除法' not in draft['data']['title']
    from datetime import date
    later=str(date.fromisoformat(h.day)+timedelta(days=2))
    params=dict(items=rows,day=later,lesson=lesson,topic='times')
    draft=h.doc(h.invoke('parent/tutor/edit',**ref(draft),**params))
    assert draft['data']['day']==later
    task=h.publish(draft,**params)
    assert task['date']==later and h.invoke('parent/tutor/preview',**(opts|dict(day=later)))['planned']==5
    assert task['task'] not in {r['id'] for r in ok(h.host.get('/api/home'))['tasks']}
    assert not h.log

def test_cloud_scope_excludes_unrelated_current_lesson(h):
    h.setup()
    h.answer=lambda *a:result(calc()|dict(prompt='□ × 6 = 36',answer='6',why='六六三十六'))
    opts=dict(lesson=h.s.bycode['ma0901'],topic='times',scope='topic',lane='补因数',tables=[6,7],amount=1,seed=uuid.uuid4().hex)
    local=h.invoke('parent/tutor/generate',**opts)
    d=h.wait(h.invoke('parent/tutor/generate',**opts,cloud=True))
    assert local['id']!=d['id']
    assert '补因数' in h.log[-1][1] and '有余数除法的意义' not in h.log[-1][1]
    assert len(h.log)==5


def test_wrong_photo_uses_correct_table_and_requires_fresh_questions(h):
    h.setup()
    h.answer=lambda m,p,pic:result(dict(num='1',prompt='6 × 7 =',read='48')) if pic else result(dict(num='1',answer='42',why='六七四十二'))
    d=h.wait(h.analyze(h.photo()))
    row=d['data']['items'][0]
    row['review']='错'
    h.publish(d,lesson='',topic='')
    origin=dict(source=d['id'],index=0)
    b=ok(h.host.get('/api/parent/tutor/prepare',params=origin))
    assert b['lesson']==h.s.bycode['ma0401'] and b['tables']==[7] and b['inferred']
    assert b['topic']=='times' and b['lane']=='口诀求积'
    cfg={k:b[k] for k in ('source','index','lesson','topic','lane','scope','tables','request')}
    cfg.update(amount=5,mode='base',seed=uuid.uuid4().hex)
    local=h.doc(h.invoke('parent/tutor/generate',**cfg))
    from school.tutor_grounding import practice_key
    original=practice_key(row)
    assert practice_key(dict(prompt='7 × 6 = ？'))==original
    assert len(local['data']['items'])==5
    for v in local['data']['items']+local['data']['alternatives']:
        assert h.s.training.bank.cards[v['src']].table==7 and practice_key(v)!=original
    h.answer=lambda *a:result(calc()|dict(prompt='7 × 6 =',answer='42',why='六七四十二'))
    cloud=h.wait(h.invoke('parent/tutor/generate',cloud=True,**cfg))
    assert '与原题相同' in cloud['data']['items'][0]['flag']
    assert h.post('parent/tutor/publish',**ref(cloud),items=cloud['data']['items'],
        lesson=b['lesson'],topic='times',checked=True,day=h.day).is_error
    # Four capability checks, one photo read and one generation. Simple arithmetic is solved locally.
    assert len(h.log)==6 and sum(bool(pic) for _,_,pic in h.log)==3

