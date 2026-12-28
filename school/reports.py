"""Day and Monday-based reports use the timestamp of each event in China Standard Time.
Neither later retries nor a subsequent successful review changes past totals.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, timedelta
import json
from .storage import rows,one,insist
from .learning import SUBJECTS,parse_day

OUTCOMES=('independent','corrected','helped','explained','speak','open')
def period(day,week):
    d=parse_day(day)
    insist(2000<=d.year<=2099,"请选择 2000 至 2099 年的日期。")
    start=d-timedelta(days=d.weekday()) if week else d
    length=timedelta(days=7 if week else 1)
    return start,start+length,length
def empty():
    return {k:0 for k in (*OUTCOMES,"completed","done","attempts","mistakes","pending","supported","recovered","checks","again","passes")}

def tally(stats,entry):
    result=entry['result']
    if result:
        stats['completed']+=1
        stats[result]+=1
        if result not in ('speak','open'):
            stats['done']+=1
    stats['attempts']+=entry['attempts']
    stats['mistakes']+=int(entry['mistake'])
    stats['pending']+=int(entry['mistake'] and not entry['solved'])
    stats['supported']+=int(entry['supported'])
    stats['recovered']+=entry['recovered']
    stats['checks']+=entry['passes']+entry['again']
    stats['again']+=entry['again']
    stats['passes']+=entry['passes']

def ledger(c,left:date,right:date):
    lo,hi=left.isoformat(),right.isoformat()
    # Aggregate by work first, before joining. Attempts and checks are separate events.
    query="""
    WITH attempts_in AS (
     SELECT work,COUNT(*) n,MAX(at) last FROM attempts WHERE at>=:lo AND at<:hi GROUP BY work),
    hints_in AS (
     SELECT work,MAX(level) level,MAX(at) last FROM guidance WHERE at>=:lo AND at<:hi GROUP BY work),
    checks_in AS (
     SELECT work,SUM(verdict='pass') passes,SUM(verdict='again') again,MAX(at) last
     FROM check_history WHERE at>=:lo AND at<:hi GROUP BY work),
    recovered_in AS (
     SELECT solved_by work,COUNT(*) n FROM mistakes WHERE solved>=:lo AND solved<:hi GROUP BY solved_by),
    active AS (
     SELECT id FROM work WHERE finished>=:lo AND finished<:hi
     UNION SELECT work FROM attempts_in UNION SELECT work FROM hints_in
     UNION SELECT work FROM checks_in)
    SELECT w.id,w.lesson,w.subject,w.skill,w.point,w.caption,w.kind,w.stage,w.cycle,
           json_extract(w.snapshot,'$.prompt') prompt,
           CASE WHEN w.finished>=:lo AND w.finished<:hi THEN w.result ELSE NULL END result,
           CASE WHEN w.finished>=:lo AND w.finished<:hi THEN w.finished ELSE NULL END finished,
           a.n attempts,a.last last_answer,g.level level,g.last last_help,
           CASE WHEN m.opened>=:lo AND m.opened<:hi THEN 1 ELSE 0 END mistake,
           CASE WHEN m.solved<:hi THEN m.solved ELSE NULL END solved,
           r.n recovered,k.passes,k.again,k.last last_check,
           (SELECT verdict FROM check_history h WHERE h.work=w.id AND h.at<:hi
            ORDER BY h.day DESC LIMIT 1) verdict
    FROM active x JOIN work w ON x.id=w.id LEFT JOIN attempts_in a ON a.work=x.id
       LEFT JOIN hints_in g ON g.work=x.id LEFT JOIN mistakes m ON m.work=x.id
       LEFT JOIN recovered_in r ON r.work=x.id LEFT JOIN checks_in k ON k.work=x.id
    WHERE w.stage<>'ahead'
    """
    recs=rows(c,query,dict(lo=lo,hi=hi))
    for r in recs:
        r["at"]=max(r.pop(k) or '' for k in ('last_answer','finished','last_help','last_check'))
        for key in ('attempts','level','recovered','passes','again'):r[key]=r[key] or 0
        r['mistake']=bool(r['mistake'])
        r['supported']=r['level']>0
    return sorted(recs,key=lambda r:(r['at'],r['id']),reverse=True)

def interest(st):
    if st['pending'] or st['explained'] or st['again']:return 0
    if st['helped'] or st['corrected'] or st['supported']:return 1
    if st['speak']>st['checks']:return 2
    if st['recovered']:return 3
    return 4

def describe(st,top):
    if top is None:return '还没有学习记录。'
    skill=top['skill']
    if st['pending']:return '先看看“'+skill+'”的作答，换一道同类题。'
    if st['again']:return '找一句听过的示范，陪孩子再读一次。'
    if st['explained']:return '看过讲解的内容，可以隔一天换题再试。'
    if st['recovered']:return '已经独立做对同类新题，可以请孩子讲讲方法。'
    if st['helped'] or st['corrected'] or st['supported']:return '试着不看提示，再说说“'+skill+'”是怎么想的。'
    if st['speak'] and any(not v['verdict'] and v['result']=='speak' for v in top['records']):
        return '可当面听孩子读一句，单独记下抽查结果。'
    if st['checks'] and not st['completed']:return '本期只记录了朗读抽查。'
    if st['done']:return '可以请孩子挑一道题，说给家人听。'
    return '和孩子聊聊今天练习的收获。'

def tutor_report(c,start,end):
    """A separate family follow-up list. It never creates or counts a work event."""
    from .tutor_content import arithmetic_group,TOPICS
    lo,hi=start.isoformat(),end.isoformat()
    pending,follow,helped=[],[],[]
    # The current queue is restricted to submissions in the period. A correction
    # or a scheduled follow-up can occur days after its source was submitted.
    records=c.execute("""
        SELECT d.id,d.kind,d.state,d.created,d.data,w.skill,w.subject
        FROM tutor_docs d LEFT JOIN work w ON d.kind IN ('judge','explain')
            AND w.id=json_extract(d.data,'$.work')
        WHERE d.created<? AND d.kind IN ('judge','explain','photo','paper','generate')
            AND (d.state='reviewed' OR d.created>=?)
            AND d.state NOT IN ('published','superseded')
            AND (w.stage IS NULL OR w.stage<>'ahead')
        ORDER BY d.created DESC,d.rowid DESC""",(hi,lo))
    for key,kind,state,created,raw,skill,sub in records:
        data=json.loads(raw)
        if data.get('ahead'):continue
        lesson=data.get('lesson') or ''
        subject=sub or (lesson[0] if lesson and lesson[0] in SUBJECTS else '')
        source=dict(id=key,kind=kind,subject=subject,day=created[:10],title=data.get('title','')[:100])
        if kind=='explain':
            if state=='ready':helped.append(dict(source,level=data.get('level',1)))
            continue
        if state!='reviewed':
            if (state in ('waiting','draft') or (state=='ready' and kind=='judge')
                or (state=='failed' and kind in ('photo','paper'))):
                pending.append(dict(source,state=state))
            continue
        if kind not in ('photo','judge'):continue
        review_requests=[]
        for index,item in enumerate(data.get('items',[])):
            if item.get('review')!='错':continue
            requested=item.get('requestedAt') or ''
            if item.get('needsReview') and not item.get('fixed') and lo<=requested<hi:
                review_requests.append(requested[:10])
            # Early 1.4 records have no confirmation timestamp. The submission
            # date remains stable even when an unrelated row is corrected.
            confirmed=(item.get('confirmedAt') or created)[:10]
            if confirmed>=hi:continue
            fixed=item.get('fixed','')
            due=item.get('due','')
            if fixed>=hi:
                # A later correction rescheduled the original next-day reminder.
                due=(parse_day(confirmed)+timedelta(days=1)).isoformat()
                fixed=''
            attempts=sum(lo<=a.get('day','')<hi for a in item.get('attempts',[]))
            if not (lo<=confirmed or lo<=fixed or attempts or lo<=due<hi):continue
            prompt=item.get('prompt','')
            topic=TOPICS.get(data.get('topic'))
            focus=arithmetic_group(prompt) or item.get('tag') or skill or (topic[1] if topic else '')
            follow.append(dict(source,index=index,num=item.get('num',''),title=prompt[:100],
                               focus=focus[:60],confirmed=confirmed if confirmed>=lo else '',
                               corrected=fixed if fixed>=lo else '',alreadyFixed=bool(fixed),due=due,
                               attempts=attempts))
        if review_requests:
            pending.append(dict(source,state='correction',day=max(review_requests),requests=len(review_requests)))
    pending.sort(key=lambda row:row['day'],reverse=True)
    follow.sort(key=lambda row:(row['alreadyFixed'],row['due'] or '9999'))
    return dict(pending=pending,follow=follow,helped=helped)

def summary(c,study,day,week=False):
    start,end,length=period(day,week)
    total,prev=empty(),empty()
    previous_by=defaultdict(empty)
    previous_points=defaultdict(empty)
    for r in ledger(c,start-length,start):
        tally(prev,r)
        tally(previous_by[r['subject']],r)
        tally(previous_points[r['point']],r)
    subjects={}
    for sub in SUBJECTS:
        subjects[sub]=dict(counts=empty(),previous=previous_by[sub],points={},lessons={})
    current=ledger(c,start,end)
    for r in current:
        tally(total,r)
        s=subjects[r['subject']]
        tally(s['counts'],r)
        l=s['lessons'].setdefault(r['lesson'],dict(id=r['lesson'],caption=r['caption'],completed=0,attempts=0))
        l['completed']+=int(bool(r['result']))
        l['attempts']+=r['attempts']
        point=s['points'].setdefault(r['point'],dict(id=r['point'],caption=r['caption'],lesson=r['lesson'],
                 skill=r['skill'],counts=empty(),previous=previous_points[r['point']],records=[]))
        tally(point['counts'],r)
        point['records'].append(r)
    for sub,s in subjects.items():
        pts=sorted(s['points'].values(),key=lambda v:interest(v['counts']))
        # Prefer a genuinely unresolved mistake for the specific suggested skill.
        pts.sort(key=lambda v:not bool(v['counts']['pending']))
        s['points']=pts
        s['lessons']=list(s['lessons'].values())
        s['advice']=describe(s['counts'],pts[0] if pts else None)
    days=[]
    if week:
        # A week can contain multiple attempts on different days for a single question.
        for n in range(7):
            d=start+timedelta(days=n)
            sums=empty()
            for row in ledger(c,d,d+timedelta(days=1)):
                tally(sums,row)
            days.append(dict(day=d.isoformat(),counts=sums))
    return dict(start=start.isoformat(),end=(end-timedelta(days=1)).isoformat(),week=week,today=study.today(),
                previousStart=(start-length).isoformat(),counts=total,previous=prev,subjects=subjects,days=days,
                tutor=tutor_report(c,start,end))

def detail(c,study,key):
    work=one(c,"SELECT * FROM work WHERE id=?",(key,))
    insist(work,"没有找到这道练习的记录。",404)
    question=json.loads(work.pop("snapshot"))
    tries=rows(c,"SELECT num,answer,correct,help,at FROM attempts WHERE work=? ORDER BY num",(key,))
    guidance=rows(c,"SELECT level,reason,at FROM guidance WHERE work=? ORDER BY level",(key,))
    checks=rows(c,'SELECT verdict,at FROM check_history WHERE work=? ORDER BY at DESC',(key,))
    mistake=one(c,'SELECT opened,solved,solved_by FROM mistakes WHERE work=?',(key,))
    related=rows(c,"""SELECT m.work id,m.opened,w.caption,json_extract(w.snapshot,'$.prompt') prompt
                   FROM mistakes m JOIN work w ON m.work=w.id WHERE m.solved_by=? ORDER BY m.opened DESC""",(key,))
    available=bool((tries or guidance) and work['lesson'] in study.lessons and
                   any(v!=work['item'] for v in study.banks.get(work['point'],[])))
    source=one(c,"""SELECT d.id,d.kind FROM tutor_cards t JOIN tutor_docs d ON d.id=t.doc
                   WHERE t.id=? AND d.state='published'""",(work['item'],))
    tutor=rows(c,"""SELECT id,kind,state,created,json_extract(data,'$.level') level,
                   json_extract(data,'$.tip') tip FROM tutor_docs
                   WHERE kind IN ('judge','explain') AND state IN ('ready','draft','reviewed')
                   AND json_extract(data,'$.work')=? ORDER BY created,rowid""",(key,))
    archived=not source and work['item'] not in study.items and work['item'] not in study.training.bank.cards
    from .companion import read
    return dict(work=work,question=question,assist=read(c,'activities:'+key),attempts=tries,guidance=guidance,checks=checks,mistake=mistake,
                related=related,similar=available,archived=archived,tutor=tutor,tutorSource=source)

