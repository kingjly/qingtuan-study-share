"""Short cumulative review sessions. A question retains its original lesson and review work ID."""
from __future__ import annotations
import json
from .storage import insist,one,rows,compact

def choose(study,c,book,scope,mode='mix',limit=5,series=''):
    insist(mode in ('mix','base','deep') and limit in (5,10,15),'请重新选择难度和题量。')
    from .learning import uid
    insist(book in study.pack['books'],"请选择要复习的课本。")
    sub=book[0]
    day=study.today()
    keys=[key for key in study.lessons if key[:2]==book]
    short=study.pack['books'][book]['name']
    caption=short+' · 整册复习'
    if scope=='class':
        allowed=set(study.eligible(c,sub,study.positions(c).get(sub)))
        keys=[k for k in keys if k in allowed]
        caption=short+' · 已学内容'
    elif scope!='book':
        insist(len(scope)==4 and scope[:2]==book,"请重新选择单元。")
        keys=[key for key in keys if key[:4]==scope]
        if keys:caption=short+' · '+study.lessons[keys[0]]['unit']
    insist(keys,'这里还没有课，换一个复习范围吧。')
    topic=study.rounds.get(book,{}).get(series) if series else None
    if series:
        insist(topic and mode=='mix','请重新选择上册专项。')
        caption=short+' · '+topic['title']
        if topic['fixed']:
            insist(scope=='book','综合闯关包含整册内容，请选择整册。')
            # Keep the published form stable. Every item retains its own home task identity.
            items=topic['items']
            p=study.plan(day,study.items[items[0]]['lesson'],'review',items,'mix',
                         task_id=uid('form',day,book,series,items))
            return dict(**p,scope=scope,book=book,series=series,mode=mode,limit=len(items))|dict(caption=caption)
    # Reopening the same collection today continues the group, even across devices.
    name='revision:'+uid(study.version,day,book,scope,keys,mode,limit,series)
    saved=one(c,"SELECT value FROM meta WHERE name=?",(name,))
    if saved:
        old=json.loads(saved['value'])
        if study.valid(old):
            shown=study.display_plans(c,[old])[0]
            if shown['done']<shown['total']:return old
    parents={item for p in study.scheduled(c,day,True)
             if p['cycle']==0 and study.valid(p)
             for item in p['items']}
    done={r['item'] for r in rows(c,"SELECT item FROM work WHERE day=? AND stage<>'ahead' AND cycle=0 AND finished IS NOT NULL",(day,))}
    prior={r['item']:r['latest'] for r in rows(c,"""SELECT item,MAX(updated) AS latest FROM work
           WHERE subject=? AND stage<>'ahead' AND (finished IS NOT NULL OR tries>0) GROUP BY item""",(sub,))}
    trouble=rows(c,"""SELECT w.point,w.item FROM mistakes m JOIN work w ON m.work=w.id
                         WHERE w.subject=? AND m.solved IS NULL""",(sub,))
    weak={r['point'] for r in trouble}
    avoid={r['item'] for r in trouble}
    if topic:
        bank=[study.items[k] for k in topic['items'] if study.items[k]['lesson'] in keys and k not in done]
    else:
        bank=[study.items[item] for key in keys for item in study.pools[key]
              if item not in done and (mode=='mix' or bool(study.items[item].get('challenge'))==(mode=='deep'))]
    insist(bank,'这个范围今天已经复习完了。休息一下，明天再来吧。')
    chosen=[]
    topics=set()
    units=set()
    lessons=set()
    skills=set()
    def rank(q):
        item,key=q['id'],q['lesson']
        skill=q['skill'].split(' · ')[0]
        # Honour explicit homework, then prefer new probes of a known difficulty.
        # Vary lesson, skill and unit before rotating previously seen examples.
        hard=bool(q.get('challenge'))
        target=len(chosen)%5 in (1,3)
        return (item not in parents,not topic and mode=='mix' and hard!=target,q['point'] in topics,
             q['point'] not in weak or item in avoid,item in prior,item in avoid,
             key in lessons,key[:4] in units,skill in skills,prior.get(item,''),uid(day,item))
    while bank and len(chosen)<limit:
        best=min(bank,key=rank)
        bank.remove(best)
        chosen.append(best['id'])
        lessons.add(best['lesson'])
        units.add(best['lesson'][:4])
        skills.add(best['skill'].split(' · ')[0])
        topics.add(best['point'])
    plan=study.plan(day,study.items[chosen[0]]['lesson'],'review',chosen,'mix',
                    task_id=uid('mixed',day,book,scope,mode,limit,series,chosen))
    plan.update(caption=caption,scope=scope,book=book,mode=mode,limit=limit,series=series)
    c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(name,compact(plan)))
    return plan

