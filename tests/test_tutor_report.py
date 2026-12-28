"""Parent-only drill-down, using synthetic records and a local model double."""
import json
from datetime import timedelta
from school.learning import uid
from school.reports import summary
from school.tutor import create,change,getdoc
from test_learning import family
from test_tutor import h,ok,calc,result


def test_tutor_periods_and_follow_up(family):
    s,clock=family
    sunday=s.today()
    with s.store.connect(write=True) as c:
        baseline=summary(c,s,sunday)
        assert baseline['tutor']==dict(pending=[],follow=[],helped=[])
        picture=create(c,s,uid('photo'),'photo','waiting','local',
                       dict(title='手写作业',private='sensitive-test',items=[]))
        create(c,s,uid('audit'),'audit','ready','local',dict(title='连通测试'))
        create(c,s,uid('ahead'),'judge','ready','local',dict(title='提前挑战',ahead=True))
        create(c,s,uid('old'),'judge','superseded','local',dict(title='已作废的建议'))
        create(c,s,uid('gone'),'explain','failed','local',dict(title='失败的建议'))
        pending=summary(c,s,sunday)['tutor']
        assert [r['id'] for r in pending['pending']]==[picture['id']]
        assert 'sensitive-test' not in json.dumps(pending)
        assert not pending['helped'] and not pending['follow']

        clock[0]+=timedelta(days=1)
        monday=s.today()
        tuesday=(clock[0]+timedelta(days=1)).date().isoformat()
        wednesday=(clock[0]+timedelta(days=2)).date().isoformat()
        picture['data'].update(lesson=s.bycode['ma0703'],items=[
            dict(num='1',review='对'),dict(num='2',review='略'),dict(num='3',review='空'),
            dict(num='4',prompt='37＋26 =',review='错',confirmedAt=s.now(),read='sensitive-test',due=tuesday)])
        picture=change(c,s,picture,'reviewed')
        assert summary(c,s,sunday,True)['tutor']==dict(pending=[],follow=[],helped=[])
        monday_report=summary(c,s,monday)
        row,=monday_report['tutor']['follow']
        assert row['subject']=='m' and row['focus']=='进位加' and row['index']==3
        assert row['confirmed']==monday and not row['corrected'] and row['due']==tuesday
        assert 'sensitive-test' not in json.dumps(monday_report['tutor'])
        assert monday_report['counts']==baseline['counts']
        clock[0]+=timedelta(days=1)
        due,=summary(c,s,tuesday)['tutor']['follow']
        assert not due['confirmed'] and not due['alreadyFixed']
        picture['data']['items'][3].update(fixed=tuesday,due=wednesday,attempts=[
            dict(day=tuesday,text='sensitive-test'),dict(day=tuesday,text='63')])
        picture=change(c,s,picture,'reviewed')
        assert summary(c,s,monday)['tutor']==monday_report['tutor']
        corrected,=summary(c,s,tuesday)['tutor']['follow']
        assert corrected['corrected']==tuesday and corrected['attempts']==2 and not corrected['confirmed']
        assert corrected['due']==wednesday and corrected['alreadyFixed']
        week=summary(c,s,tuesday,True)
        combined,=week['tutor']['follow']
        assert combined['confirmed']==monday and combined['corrected']==tuesday
        assert week['counts']==baseline['counts']
        # A parent's correction withdraws the row without editing the learning ledger.
        picture['data']['items'][3]['review']='对'
        change(c,s,picture,'reviewed')
        assert not summary(c,s,tuesday,True)['tutor']['follow']


def test_tutor_source_and_history_in_parent_record(h):
    h.setup()
    h.answer=lambda *args:result(calc())
    lesson=h.s.bycode['ma0703']
    draft=h.wait(h.invoke('parent/tutor/generate',lesson=lesson,topic='calc',scope='topic',
                          cloud=True,amount=1,seed=uid('report-test')))
    task=h.publish(draft,lesson=lesson,topic='calc')
    q=ok(h.child.post('/api/study',json=dict(task=task['task'])))['questions'][0]
    q=h.event(q,answer='53')
    request=dict(mode='explain',work=q['work'],revision=q['revision'],level=1)
    h.answer=lambda *args:'{"tip":"先看看个位。"}'
    explanation=h.wait(h.ask(**request),'ready')
    assert h.ask(**request)['id']==explanation['id']
    url='/api/parent/record/'+q['work']
    assert h.child.get(url).status_code==403
    detail=ok(h.host.get(url))
    assert not detail['archived']
    assert detail['tutorSource']==dict(id=draft['id'],kind='generate')
    trace,=detail['tutor']
    assert trace['id']==explanation['id'] and trace['tip']=='先看看个位。'
    report=ok(h.host.get('/api/parent/report',params=dict(day=h.day)))
    assert not report['tutor']['pending'] and not report['tutor']['follow']
    hint,=report['tutor']['helped']
    assert hint['id']==explanation['id'] and hint['level']==1 and hint['subject']=='m'
    assert report['counts']['attempts']==1 and report['counts']['completed']==0
    assert h.token not in json.dumps(report)


def test_open_judge_pending_and_revised(family):
    s,_=family
    with s.store.connect(write=True) as c:
        lesson=s.bycode['ca0302']
        q=next(v for v in s.study(c,lesson=lesson,stage='preview')['questions'] if v['kind']=='open')
        key=uid('judge')
        create(c,s,key,'judge','ready','local',dict(title=q['prompt'],work=q['work'],
               lesson=lesson,decision='再试一次',answer='private-input'))
        report=summary(c,s,s.today())
        assert report['tutor']['pending'][0]['subject']=='c'
        assert not report['tutor']['follow'] and not report['counts']['mistakes']
        assert 'private-input' not in json.dumps(report)
        d=getdoc(c,key)
        d['data']['items']=[dict(prompt=q['prompt'],num='1',review='错',due='2026-12-28')]
        change(c,s,d,'reviewed')
        tutor=summary(c,s,s.today())['tutor']
        assert not tutor['pending'] and tutor['follow'][0]['confirmed']==s.today()


def test_child_requested_review_uses_request_date_and_groups_one_document(family):
    s,clock=family
    sunday=s.today()
    with s.store.connect(write=True) as c:
        rows=[dict(num=str(i),prompt='说一句话',review='错',confirmedAt=s.now(),
                   due='2026-12-28',attempts=[]) for i in (1,2)]
        doc=create(c,s,uid('review-requests'),'photo','reviewed','local',
                   dict(title='语文作业',lesson=s.bycode['ca0302'],items=rows))
        clock[0]+=timedelta(days=1)
        monday=s.today()
        items=doc['data']['items']
        items[0].update(needsReview=True,requestedAt=s.now(),
                        attempts=[dict(day=monday,text='private-child-answer')])
        doc=change(c,s,doc,'reviewed')
        clock[0]+=timedelta(days=1)
        tuesday=s.today()
        doc['data']['items'][1].update(needsReview=True,requestedAt=s.now(),
                                       attempts=[dict(day=tuesday,text='private-child-answer')])
        doc=change(c,s,doc,'reviewed')
        assert not summary(c,s,sunday,True)['tutor']['pending']
        for day in (monday,tuesday):
            pending,=summary(c,s,day)['tutor']['pending']
            assert pending['day']==day and pending['requests']==1
        week=summary(c,s,tuesday,True)
        pending,=week['tutor']['pending']
        assert pending['id']==doc['id'] and pending['requests']==2 and pending['day']==tuesday
        assert pending['state']=='correction' and pending['subject']=='c'
        assert 'private-child-answer' not in json.dumps(week)
        assert len(week['tutor']['follow'])==2 and not any(r['confirmed'] for r in week['tutor']['follow'])
        assert not week['counts']['mistakes'] and not week['counts']['attempts']
        doc['data']['items'][0].update(needsReview=False,fixed=tuesday,due='2026-12-30')
        doc=change(c,s,doc,'reviewed')
        assert not summary(c,s,monday)['tutor']['pending']
        assert summary(c,s,tuesday,True)['tutor']['pending'][0]['requests']==1
        doc['data']['items'][1].update(needsReview=False,fixed=tuesday,due='2026-12-30')
        change(c,s,doc,'reviewed')
        week=summary(c,s,tuesday,True)
        assert not week['tutor']['pending']
        assert [r['corrected'] for r in week['tutor']['follow']]==[tuesday,tuesday]
        assert not week['counts']['independent']
