"""Cross-lesson plans share the ordinary work ledger; only deliberate repeats and previews are separate."""
from collections import defaultdict, Counter
from datetime import date, timedelta
import json
from .storage import compact, insist, rows, one
from .skill_bank import Bank, TOPICS, identity, Card
from .learning import workid, parse_day, uid
from . import words

GRADES=['初学','待巩固','已掌握','熟练']

def load_meta(c,key,default):
    row=c.execute("SELECT value FROM meta WHERE name=?",(key,)).fetchone()
    return json.loads(row[0]) if row else default

def cap(c):
    return load_meta(c,'focus:limit',0)

class Training:
    def __init__(self,study):
        self.s=study
        self.bank=Bank(study)
        self.menu=[dict(id=k,subject=v[0],name=v[1],desc=v[2],lanes=self.bank.lanes[k])
                   for k,v in TOPICS.items()]

    def sheets(self,c):
        dynamic={}
        for book in ('ca','cb'):
            for card in self.bank.teacher(book,load_meta(c,'sheet:'+book,[])):
                dynamic[card.id]=card
        for row in c.execute('SELECT id,card FROM tutor_cards'):
            data=json.loads(row['card'])
            if data['q']['lesson'] in self.s.lessons:dynamic[row['id']]=Card(**data)
        return dynamic

    def eligible(self,c):
        positions=self.s.positions(c)
        return set(i for sub in 'cme' for i in self.s.eligible(c,sub,positions.get(sub)))

    def options(self,c,cfg,eligible=None,extra=None):
        topic=cfg['topic']
        insist(topic in TOPICS,'找不到专项。')
        lane=cfg.get('lane','')
        insist(not lane or lane in self.bank.lanes[topic],'请重新选择小目标。')
        allowed=eligible if eligible is not None else self.eligible(c)
        query=cfg.get('search','').lower().strip()
        tables=cfg.get('tables',[])
        formula=query.replace(' ','').replace('x','×').replace('*','×')
        mode=cfg.get('mode','mix')
        ahead=cfg.get('ahead',False)
        book=cfg.get('book','')
        if lane=='老师听写单':
            pool=(self.sheets(c) if extra is None else extra).values()
        else:pool=self.bank.topics[topic]
        for card in pool:
            if lane and lane!=card.lane:continue
            if book and card.lesson[:2]!=book:continue
            if cfg.get('unit') and not card.lesson.startswith(cfg['unit']):continue
            if not ahead and card.lesson not in allowed and lane!='老师听写单':continue
            if tables and card.table not in tables:continue
            if mode!='mix' and (mode=='deep')!=card.deep:continue
            if query and query not in (' '.join([card.label,card.lane,card.q['prompt'],card.q.get('body',''),
                                  self.s.lessons[card.lesson]['title'],self.s.lessons[card.lesson]['unit']])).lower():
                if card.lane!='口诀求积':continue
                fact=card.label.replace(' ','')
                cn=fact.replace('×','').translate(str.maketrans('123456789','一二三四五六七八九'))
                if formula not in (fact,fact[::-1],cn):continue
            yield card

    def completed(self,c,day):
        return {r['item']:r for r in rows(c,"""SELECT id,item,stage,level,tries,result,finished,day
          FROM work WHERE day=? AND cycle=0 AND stage<>'ahead' AND finished IS NOT NULL ORDER BY finished""",(day,))}

    def status(self,c):
        return {r['target']:r for r in rows(c,"SELECT * FROM focus_progress")}

    def choose(self,c,cfg,day,source,seed='',preview=False,eligible=None,extra=None):
        pool=list(self.options(c,cfg,eligible,extra))
        lookup={v.id:v for v in pool}
        pins=cfg.get('pins',[])
        amount=cfg['amount']
        insist(len(pins)<=amount and len(pins)==len(set(pins)),'必练题不能重复或超过总量。')
        selected=[lookup[x] for x in pins if x in lookup]
        seen={v.face for v in selected}
        insist(len(seen)==len(selected),'两道必练题的内容相同，请换一道。')
        missing=len(pins)-len(selected)
        if preview:insist(not missing,'必练题超出了当前范围，请刷新后重新选择。')
        done=self.completed(c,day) if not cfg.get('ahead') and not cfg.get('repeat') else {}
        exposed={r[0] for r in c.execute("""SELECT DISTINCT l.face FROM focus_log l JOIN work w ON w.id=l.work
                    WHERE w.day=? AND w.stage='ahead' AND (w.finished IS NOT NULL OR w.level>0)""",(day,))}
        if cfg.get('ahead') and not cfg.get('repeat'):
            done={r[0]:True for r in c.execute("SELECT item FROM work WHERE day=? AND stage='ahead' AND cycle=0 AND finished IS NOT NULL",(day,))}
        state=self.status(c)
        # Match explicit work first. One actual exercise can occupy only one position.
        target_count=Counter(x.target for x in selected)
        counts=Counter(x.table for x in selected)
        lanes=Counter(x.lane for x in selected)
        skip={lookup[k].face for k in cfg.get('skip',[]) if k in lookup}
        prior={r[0]:r[1] for r in c.execute("SELECT item,MAX(day) FROM work WHERE finished IS NOT NULL AND day<? AND stage<>'ahead' GROUP BY item",(day,))}
        ranks={}
        for v in pool:
            progress=state.get(v.target)
            due=bool(progress and progress['due']<=day)
            ranks[v.id]=(0 if due and self.valid_new(progress,v) else 1 if progress and progress['grade']<2 else 2,
                         int(bool(progress and progress['face']==v.face)),prior.get(v.id,''),identity(day,seed,v.id))
        # Same prompt from several lessons represents a single slot, even if IDs differ.
        canonical={}
        existing_faces={lookup[k].face for k in done if k in lookup}
        for v in pool:
            if v.face in seen or v.face in skip:continue
            if not cfg.get('ahead') and v.face in exposed and v.id not in done:continue
            if v.face in existing_faces and source!='parent':continue
            if v.face not in canonical or v.id in done:canonical[v.face]=v
        available=list(canonical.values())
        def rank(v):
            already=v.id in done
            wanted=cfg.get('mode')=='mix' and (len(selected)%5 in (1,3))
            priority,repeat,last,tie=ranks[v.id]
            return (not already,priority,counts[v.table] if v.table else 0,lanes[v.lane] if not cfg.get('lane') else 0,
                    target_count[v.target],repeat,v.deep!=wanted,last,tie)
        while len(selected)<amount-missing and available:
            card=min(available,key=rank)
            selected.append(card)
            seen.add(card.face)
            target_count[card.target]+=1
            counts[card.table]+=1
            lanes[card.lane]+=1
            available=[v for v in available if v.face!=card.face and
                       (v.lane not in ('口诀求积','看拼音写字','词语听写','看图说词','看图认词','看字认读') or v.target!=card.target)]
        return selected,pool,missing

    def preview(self,c,cfg,parent=False,offset=0):
        day=cfg.get('day') or self.s.today()
        selected,pool,_=self.choose(c,cfg,day,'parent' if parent else 'free',cfg.get('seed',''),True)
        count=len({v.face for v in pool})
        out=dict(available=count,total=len(selected),day=day)
        if not parent:
            key=uid('focus-free',day,cfg)
            row=one(c,'SELECT * FROM focus_sets WHERE id=?',(key,))
            if row:
                resumed=self.progress(c,[self.draft(c,row)[0]])[0]
                if resumed['done']<resumed['total']:
                    out.update(total=resumed['total']-resumed['done'],resume=True)
        if parent:
            def info(v):
                return dict(id=v.id,label=v.label,lane=v.lane,deep=v.deep,
                         prompt=v.q['prompt'],body=v.q.get('body',''),lesson=self.s.lessons[v.lesson]['title'],
                         book=v.lesson[:2],table=v.table,face=v.face)
            choices=list({v.face:v for v in reversed(pool)}.values())[::-1]
            manual=self.s.scheduled(c,day,True)+self.parents(c,day)
            planned={workid(day,self.s.item_stage(p,k),p['cycle'],k) for p in manual for k in p['items']}
            add={workid(day,self.stage(cfg,v.id),0,v.id) for v in selected}
            out['planned']=len(planned)+(len(add) if cfg.get('repeat') else len(add-planned))
            out.update(sample=[info(v) for v in selected],choices=[info(v) for v in choices[offset:offset+24]],
                       offset=offset,limit=cap(c))
        return out

    def assign(self,c,cfg):
        day=cfg['day']
        insist(0<=(parse_day(day)-parse_day(self.s.today())).days<=30,'可安排今天起 30 天内的专项。')
        selected,_,_=self.choose(c,cfg,day,'parent',cfg.get('seed',''),True)
        insist(selected,'这个范围暂时没有可练的内容。')
        cfg=dict(cfg,amount=len(selected))
        key=uid('focus-task',day,cfg)
        if cfg.get('repeat'):
            seq=c.execute("SELECT COUNT(*) FROM focus_sets WHERE day=?",(day,)).fetchone()[0]
            cfg['cycle']=100000+seq+1
            key=uid(key,seq,self.s.now())
        c.execute("INSERT OR IGNORE INTO focus_sets VALUES(?,?,?,?,NULL,?)",
                  (key,day,'parent',compact(cfg),self.s.now()))
        return dict(id=key,total=len(selected))

    @staticmethod
    def valid_new(prog,v):
        return (not prog['deep'] or v.deep) and (prog['face']!=v.face or v.q['kind'] in ('open','speak'))

    def stage(self,plan,item):
        if plan.get('ahead'):return 'ahead'
        return self.s.origins.get(item,'practice')

    def draft(self,c,row,allowed=None,extra=None):
        cfg=json.loads(row['config'])
        allowed=self.eligible(c) if allowed is None else allowed
        extra=self.sheets(c) if extra is None else extra
        topic=cfg['topic']
        if row['fixed'] is None:
            cards,_,missing=self.choose(c,cfg,row['day'],row['source'],cfg.get('seed',''),False,allowed,extra)
        else:
            ids=json.loads(row['fixed'])
            found=[self.bank.cards.get(k) or extra.get(k) for k in ids]
            cards=[v for v in found if v and (cfg.get('ahead') or v.lesson in allowed or v.lane=='老师听写单')]
            missing=len(ids)-len(cards)
        base=TOPICS[topic]
        key=cards[0].lesson if cards else self.s.ordered[base[0]][0]
        label=base[1]+' · '+(cfg.get('lane') or '综合练习')
        if cfg.get('title'):label=cfg['title']
        if cfg.get('tables'):label+=' · '+'、'.join(map(str,cfg['tables']))+' 的口诀'
        items=[card.id for card in cards]
        if cfg.get('ahead'):label='提前挑战 · '+label
        if row['source']=='due':label='隔天再试 · '+base[1]
        plan=self.s.plan(row['day'],key,'practice',items,row['source'],cfg.get('cycle',0),cfg.get('note',''),row['id'])
        plan.update(training=topic,caption=label,ahead=cfg.get('ahead',False),missing=not items,
                    paused=missing,requested=cfg['amount'],total=len(items),done=0)
        if cfg.get('tutorDoc'):plan.update(tutorDoc=cfg['tutorDoc'],tutorOrigin=cfg.get('tutorOrigin','智能组题'))
        return plan,cards

    def groups(self,c,day,source):
        return rows(c,"SELECT * FROM focus_sets WHERE source=? AND day=? ORDER BY created,rowid",(source,day))

    def parents(self,c,day):
        plans=self.groups(c,day,'parent')
        if not plans:return []
        allowed=self.eligible(c)
        extra=self.sheets(c)
        return [self.draft(c,row,allowed,extra)[0] for row in plans]

    def progress(self,c,plans):
        if not plans:return []
        done={r[0] for r in c.execute("SELECT id FROM work WHERE day=? AND finished IS NOT NULL",(plans[0]['day'],))}
        for p in plans:
            p['total']=len(p['items'])
            p['done']=sum(workid(p['day'],self.stage(p,k),p['cycle'],k) in done for k in p['items'])
        return plans

    def free(self,c,cfg):
        day=self.s.today()
        key=uid('focus-free',day,cfg)
        row=one(c,"SELECT * FROM focus_sets WHERE id=?",(key,))
        if row:
            plan=self.progress(c,[self.draft(c,row)[0]])[0]
            if plan['done']<plan['total']:return key
        picked,pool,_=self.choose(c,cfg,day,'free',cfg.get('seed',''),True)
        insist(picked,'这里今天已经练完了。换个范围或明天再来吧。' if pool else '还没有符合条件的题目，换个范围试试。')
        c.execute("INSERT OR REPLACE INTO focus_sets VALUES(?,?,?,?,?,?)",
                  (key,day,'free',compact(cfg),compact([v.id for v in picked]),self.s.now()))
        return key


    def queue(self,c,day,allowed,extra):
        """Each target has one due date, never a stack of missed worksheets."""
        used={r[0] for r in c.execute("""SELECT DISTINCT l.target FROM focus_log l JOIN work w ON w.id=l.work
                   WHERE w.day=? AND w.finished IS NOT NULL AND w.stage<>'ahead'""",(day,))}
        # Only a character already taught for writing can be recommended on its own.
        for r in rows(c,"""SELECT l.mistake,w.lesson FROM focus_log l JOIN work w ON w.id=l.work
                       JOIN focus_progress p ON p.work=l.work WHERE l.verdict='again' AND l.mistake<>''
                       AND substr(l.checked,1,10)=? ORDER BY l.checked""",(day,)):
            v=self.writing_card(r['mistake'],r['lesson'],allowed)
            if v and v.target not in used:
                used.add(v.target)
                yield v
        exposed={r[0] for r in c.execute("""SELECT l.face FROM focus_log l JOIN work w ON w.id=l.work
                        WHERE w.stage='ahead' AND w.day=? AND (w.finished IS NOT NULL OR w.level>0)""",(day,))}
        for (raw,) in c.execute("SELECT data FROM tutor_docs WHERE state='reviewed' AND kind='photo'"):
            for it in json.loads(raw)['items']:
                if not it.get('variants') or it['due']>day or it['review']!='错':continue
                # Retest once within the same daily budget. Existing progress handles later dates.
                if any(c.execute("SELECT 1 FROM work WHERE item=? AND day>=? AND finished IS NOT NULL AND stage<>'ahead' LIMIT 1",
                        (k,it['due'])).fetchone() for k in it['variants']):continue
                for k in it['variants'][1:]:
                    v=self.bank.cards.get(k)
                    if v and v.lesson in allowed and v.target not in used and v.face not in exposed:
                        prior=one(c,'SELECT * FROM focus_progress WHERE target=?',(v.target,))
                        if prior and not self.valid_new(prior,v):continue
                        used.add(v.target)
                        yield v
                        break
        for prog in rows(c,"SELECT * FROM focus_progress WHERE due<=? AND day<? ORDER BY due,grade,target",(day,day)):
            if prog['target'] in used:continue
            available=[v for v in self.bank.targets[prog['target']] if v.lesson in allowed and self.valid_new(prog,v) and v.face not in exposed]
            available.extend(v for v in extra.values() if v.target==prog['target'] and (v.lane=='老师听写单' or v.lesson in allowed and self.valid_new(prog,v) and v.face not in exposed))
            if available:
                yield min(available,key=lambda v:(v.deep,identity(day,v.id)))

    def home(self,c,regular):
        day=self.s.today()
        parents=[p for p in regular if p['source']=='parent']
        pending=[p for p in regular if p['source']!='parent']
        parents+=self.parents(c,day)
        limit=cap(c)
        seen=set()
        def take(p,n=None):
            items=[]
            for k in p['items']:
                stage=self.stage(p,k) if p.get('training') else self.s.item_stage(p,k)
                w=workid(day,stage,p['cycle'],k)
                if w in seen:continue
                if n is not None and len(items)>=n:break
                seen.add(w)
                items.append(k)
            return {**p,'items':items} if items else None
        out=[q for p in parents if (q:=take(p))]
        before=len(seen)
        if not limit and not c.execute("SELECT 1 FROM focus_progress LIMIT 1").fetchone() and not c.execute("SELECT 1 FROM tutor_docs WHERE state='reviewed' AND kind='photo' LIMIT 1").fetchone():
            return self.s.display_plans(c,out+pending)
        # A cap limits recommendations, never a parent's explicit assignments.
        regular_ids={workid(day,p['stage'],p['cycle'],i) for p in pending for i in p['items']}
        room=len(regular_ids-seen)
        if limit:room=min(room,max(0,limit-before))
        done=self.completed(c,day)
        allowed=self.eligible(c)
        extra=self.sheets(c)
        active=self.groups(c,day,'due')
        reserved=set()
        for p in out:
            if p.get('ahead') or p['cycle']:continue
            for k in p['items']:
                v=self.bank.cards.get(k) or extra.get(k)
                if v:reserved.add(v.target)
        # Preserve ordinary recommendations already started and completed on another device.
        for p in pending:
            prior=[k for k in p['items'] if k in done]
            if prior:
                old=take({**p,'items':prior})
                if old:
                    out.append(old)
                    room=max(0,room-len(old['items']))
        for row in active:
            plan,cards=self.draft(c,row,allowed,extra)
            keep=[v.id for v in cards if v.id in done or v.target not in reserved]
            group=take({**plan,'items':keep},max(room,sum(k in done for k in keep)))
            if group:
                out.append(group)
                room=max(0,room-len(group['items']))
                reserved.update(v.target for v in cards)
        if room:
            due=defaultdict(list)
            for v in self.queue(c,day,allowed,extra):
                if v.target in reserved or v.id in done:continue
                due[v.topic].append(v)
                reserved.add(v.target)
                if sum(len(a) for a in due.values())==room:break
            for topic,group in due.items():
                ids=[v.id for v in group]
                cfg=dict(topic=topic,amount=len(ids))
                key=uid('focus-due',day,ids)
                c.execute("INSERT OR IGNORE INTO focus_sets VALUES(?,?,?,?,?,?)",
                          (key,day,'due',compact(cfg),compact(ids),self.s.now()))
                plan=self.draft(c,one(c,"SELECT * FROM focus_sets WHERE id=?",(key,)),allowed,extra)[0]
                selected=take(plan,room)
                if selected:
                    out.append(selected)
                    room-=len(selected['items'])
        for plan in pending:
            if not room:break
            selected=take(plan,room)
            if selected:
                # Keep one task ID and one resume position for a split, partially completed group.
                prev=next((p for p in out if p['id']==selected['id']),None)
                if prev:prev['items'].extend(selected['items'])
                else:out.append(selected)
                room-=len(selected['items'])
        return self.s.display_plans(c,out)

    def resume(self,c,key):
        r=one(c,"SELECT * FROM focus_sets WHERE day=? AND id=?",(self.s.today(),key))
        if not r:return None
        if r['source']=='free':return self.progress(c,[self.draft(c,r)[0]])[0]
        return next((p for p in self.home(c,self.s.scheduled(c,self.s.today())) if p['id']==key),None)

    def start(self,c,key):
        s=self.s
        row=one(c,"SELECT * FROM focus_sets WHERE day=? AND id=?",(s.today(),key))
        insist(row,'今天的安排有变化，请回到首页。',409)
        draft,cards=self.draft(c,row)
        plan=draft if row['source']=='free' else self.resume(c,key)
        insist(plan and plan['items'],'课堂进度或任务发生变化，请重新选择。',409)
        if row['fixed'] is None:
            c.execute("UPDATE focus_sets SET fixed=? WHERE id=? AND fixed IS NULL",(compact(draft['items']),key))
        card_by={v.id:v for v in cards}
        questions=[]
        now=s.now()
        for k in plan['items']:
            v=card_by[k]
            stage=self.stage(plan,k)
            w=workid(plan['day'],stage,plan['cycle'],k)
            q=v.q
            if q['kind'] in ('open','speak'):q=dict(q,selfRate=True)
            origin=s.lessons[v.lesson]
            c.execute("""INSERT OR IGNORE INTO work
                (id,day,stage,cycle,item,lesson,subject,point,skill,kind,caption,version,snapshot,opened,updated)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (w,plan['day'],stage,plan['cycle'],k,v.lesson,origin['subject'],q['point'],q['skill'],q['kind'],
                 origin['title'],s.version,compact(q),now,now))
            self.track(c,w,v)
            old=one(c,'SELECT * FROM work WHERE id=?',(w,))
            if old['finished'] and not plan['ahead'] and not c.execute("SELECT 1 FROM focus_progress WHERE target=?",(v.target,)).fetchone():
                self.advance(c,old,v,old['result'])
            info=s.question(c,w)
            questions.append(info)
        if not all(q['result'] for q in questions):
            c.execute('INSERT OR REPLACE INTO resume VALUES(1,?,?,?)',(plan['day'],compact(plan),now))
        return dict(plan=plan,questions=questions)

    def track(self,c,w,v):
        c.execute("""INSERT OR IGNORE INTO focus_log(work,target,topic,lane,label,form,face,deep)
                     VALUES(?,?,?,?,?,?,?,?)""",(w,v.target,v.topic,v.lane,v.label,v.form,v.face,int(v.deep)))

    def finish(self,c,row,result,choice):
        """Called inside the answer transaction. Work IDs make retries idempotent."""
        item=row['item']
        v=self.bank.cards.get(item)
        if not v and item.startswith('sp'):v=self.sheets(c).get(item)
        if not v:return
        logged=one(c,'SELECT * FROM focus_log WHERE work=?',(row['id'],))
        if not logged:
            # A completed exercise from another entry is evidence for an active goal.
            if not c.execute("SELECT 1 FROM focus_progress WHERE target=?",(v.target,)).fetchone():return
            self.track(c,row['id'],v)
        if result in ('open','speak'):
            choice=choice if choice in ('pass','again') else 'unrated'
            c.execute('UPDATE focus_log SET selfmark=? WHERE work=?',(choice,row['id']))
            if choice=='unrated':return
        if row['stage']!='ahead':
            self.advance(c,row,v,result,choice)

    def advance(self,c,row,v,result,choice='',checked=False):
        day=self.s.today()
        if not checked and (row['day']!=day or row.get('finished') and row['finished'][:10]!=day):return
        prev=one(c,"SELECT * FROM focus_progress WHERE target=?",(v.target,))
        if prev and prev['work']==row['id'] and not checked:return
        if not checked and c.execute("""SELECT 1 FROM focus_log l JOIN work w ON w.id=l.work
                  WHERE w.day=? AND w.stage='ahead' AND l.face=? AND (w.finished IS NOT NULL OR w.level>0)
                  AND w.updated<=? LIMIT 1""",(day,v.face,row['opened'])).fetchone():return
        paper=v.q['kind'] in ('open','speak')
        if paper and not choice:return
        clean=(choice=='pass') if paper else result=='independent'
        grade=prev['grade'] if prev else 0
        wins=prev['correct'] if prev else 0
        later=prev and prev['day']<day and day>=prev['due'] and self.valid_new(prev,v)
        if not clean:
            grade=min(grade,1)
            wins=0
        elif checked:
            grade=max(2,grade)
            wins=max(wins,2)
        elif not prev or not grade:
            grade,wins=1,1
        elif later:
            wins+=1
            grade=3 if wins>=4 else 2 if wins>=2 else 1
        elif prev:return
        if paper and not checked:grade=min(grade,2)
        gap=(1,1,3,7)[grade]
        due=(parse_day(day)+timedelta(days=gap)).isoformat()
        c.execute("INSERT OR REPLACE INTO focus_progress VALUES (?,?,?,?,?,?,?,?)",
                  (v.target,row['id'],day,v.face,grade,due,int(v.deep),wins))
        if later and clean and not paper:
            c.execute("""UPDATE mistakes SET solved=?,solved_by=? WHERE solved IS NULL AND work IN
                (SELECT l.work FROM focus_log l JOIN work w ON l.work=w.id
                 WHERE l.target=? AND w.day<? AND w.stage<>'ahead')""",(self.s.now(),row['id'],v.target,day))


    def writing_card(self,ch,lesson,allowed):
        options=[v for v in self.bank.topics['write'] if v.lane=='看拼音写字' and
                 v.label==ch and v.lesson in allowed]
        return min(options,key=lambda v:(v.lesson!=lesson,v.lesson[:2]!=lesson[:2],v.lesson),default=None)

    def inspect(self,c,work,verdict,mistake=''):
        row=one(c,"""SELECT w.*,l.target,l.label,l.lane FROM focus_log l JOIN work w ON w.id=l.work
                    WHERE w.id=? AND w.stage<>'ahead' AND w.result IN ('open','speak')""",(work,))
        insist(row,'请先完成自查。')
        q=json.loads(row['snapshot'])
        insist(not mistake or (len(mistake)==1 and mistake in q.get('checkText','') and verdict=='again'),'请重新选择错字。')
        today=self.s.today()
        now=self.s.now()
        c.execute('UPDATE focus_log SET verdict=?,mistake=?,checked=? WHERE work=?',(verdict,mistake,now,work))
        c.execute('INSERT OR REPLACE INTO focus_checks VALUES (?,?,?,?,?)',(work,today,verdict,mistake,now))
        v=self.bank.cards.get(row['item']) or self.sheets(c).get(row['item'])
        if v:self.advance(c,row,v,row['result'],verdict,checked=True)
        if mistake:
            ref=self.writing_card(mistake,row['lesson'],self.eligible(c))
            if ref:
                book=ref.lesson[:2]
                group=next(g for g in self.s.pack['characters'][book] if ref.lesson[:6] in g['codes'] and mistake in g['write'])
                words.mark(self.s,c,book,group['codes'][0]+'/write/'+mistake,2,self.s.store.epoch)
        return dict(ok=True)

    def report(self,c):
        day=self.s.today()
        log=rows(c,"""SELECT l.*,w.result,w.item,w.tries,w.level,w.day,w.finished,w.lesson,w.stage,
                   json_extract(w.snapshot,'$.prompt') AS prompt,
                   json_extract(w.snapshot,'$.checkText') AS checkText
                   FROM focus_log l JOIN work w ON w.id=l.work WHERE w.finished IS NOT NULL
                   ORDER BY w.finished DESC,w.rowid DESC""")
        stats=Counter()
        ahead=[]
        history=defaultdict(list)
        for entry in log:
            if entry['stage']=='ahead':
                ahead.append(entry)
                continue
            history[entry['target']].append(entry)
            if entry['finished'][:10]==day:
                stats['done']+=1
                stats['independent']+=int(entry['result']=='independent')
                stats['helped']+=int(entry['level']>0)
        details=[]
        checks=[]
        for target,row in self.status(c).items():
            h=history.get(target,[])
            if not h:continue
            current=h[0]
            paper=current['result'] in ('speak','open')
            checked=next((x for x in h if x['checked']),None)
            grade=GRADES[row['grade']]
            if paper and row['grade']>=2:
                grade='抽查通过' if checked and checked['verdict']=='pass' else '自查稳定'
            line=dict(**current,grade=grade,score=row['grade'],due=row['due'],history=h[:10],
                      total=len(h),lastCheck=checked)
            details.append(line)
            if paper and current['checked'] is None:
                line['reason']='上次抽查需再练' if checked and checked['verdict']=='again' else (
                    '孩子想再练一次' if current['selfmark']=='again' else '刚有进步' if row['grade']>=2 else '核对一下新本领')
                checks.append(line)
        details.sort(key=lambda x:(x['score'],x['due'],x['topic']))
        checks.sort(key=lambda x:(x['score'],x['due'],-x['total']))
        byday=Counter(v['finished'][:10] for v in log if v['stage']!='ahead')
        trend=[dict(day=str(parse_day(day)-timedelta(days=i)),n=byday[str(parse_day(day)-timedelta(days=i))]) for i in range(6,-1,-1)]
        return dict(day=day,limit=cap(c),stats=stats,details=details,checks=[v['work'] for v in checks[:6]],ahead=ahead[:40],trend=trend,
                    waiting=sum(x['due']<=day for x in details))


    def retry_choices(self,c,key):
        ref=one(c,"""SELECT l.*,w.item,w.lesson,w.stage,w.day FROM focus_log l
                     JOIN work w ON w.id=l.work WHERE l.work=? AND w.stage<>'ahead'""",(key,))
        if not ref:return None
        eligible=self.eligible(c)
        choices=self.bank.targets[ref['target']]+[v for v in self.sheets(c).values() if v.target==ref['target'] and v.id.startswith('spai')]
        return [v for v in choices if v.lesson in eligible
                and v.face!=ref['face'] and (not ref['deep'] or v.deep)]

    def retry(self,c,mistake,choices):
        insist(choices,'暂时没有符合进度的同类题，请先看原题。')
        day=self.s.today()
        key=uid('focus-retry',day,mistake)
        done=self.completed(c,day)
        v=min(choices,key=lambda card:(card.id in done,card.deep,identity(day,mistake,card.id)))
        cfg=dict(topic=v.topic,lane=v.lane,amount=1)
        c.execute("INSERT OR IGNORE INTO focus_sets VALUES(?,?,?,?,?,?)",
                  (key,day,'free',compact(cfg),compact([v.id]),self.s.now()))
        return self.start(c,key)

    def overview(self,c):
        day=self.s.today()
        result=defaultdict(lambda:dict(done=0,strong=0,due=0))
        for r in rows(c,"""SELECT l.topic,p.grade,p.due FROM focus_progress p
                           JOIN focus_log l ON p.work=l.work"""):
            line=result[r['topic']]
            line['done']+=1
            line['strong']+=int(r['grade']>=2)
            line['due']+=int(r['due']<=day)
        return result

