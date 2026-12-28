"""Subject-specific recommendations, shared tasks and the transactional attempt log."""
from __future__ import annotations
from datetime import date,timedelta
import hashlib,json,secrets
from .storage import compact,insist,rows,one

SUBJECTS="cme"
STAGES=("preview","review","practice","extend")
SAMPLES={"c":"ca0302","m":"ma0901","e":"ea0401"}
EARNED=("independent","corrected","helped")
LABELS={"independent":"独立答对","corrected":"自己改对","helped":"提示后答对","explained":"看过讲解","speak":"已跟读","open":"已自查"}
def uid(*values):
    return hashlib.sha256(compact(values).encode()).hexdigest()[:28]
def pack_identity(pack):
    # Reading assistance may be corrected without issuing a new exercise identifier.
    return pack['version']+'-'+uid(pack['books'],pack['lessons'],
              sorted((k,v.get('readQuestion')) for k,v in pack['items'].items()),
              *([pack['characters'],pack.get('papers')] if pack.get('characters') else []), *([pack['rounds']] if pack.get('rounds') else []))[:12]
def label(lesson):
    return lesson['title'] if lesson['title']!=lesson['unit'] else lesson['topic']
def workid(day,stage,cycle,item):
    return uid(day,stage,cycle,item)
def parse_day(v):
    try:
        d=date.fromisoformat(v)
        if d.isoformat()==v:return d
    except (ValueError,TypeError):pass
    insist(False,"请选择正确的日期。")
def from_task(task):
    return {**task,"items":json.loads(task["items"])}

class Learning:
    def __init__(self,store):
        self.store=store
        self.pack=store.pack
        self.lessons=self.pack["lessons"]
        self.items=self.pack["items"]
        self.bycode={v['code']:v['id'] for v in self.lessons.values()}
        self.version=pack_identity(self.pack)
        self.ordered={s:[k for k,l in self.lessons.items() if l['subject']==s] for s in SUBJECTS}
        self.rounds=self.pack.get('rounds',{})
        self.origins={item:s for l in self.lessons.values() for s,ids in l['stages'].items() for item in ids}
        self.pools={key:[] for key in self.lessons}
        self.banks={}
        for q in self.items.values():
            if q['kind'] in ('choice','order','number','parts'):
                self.pools[q["lesson"]].append(q["id"])
                self.banks.setdefault(q['point'],[]).append(q["id"])
        self._training=None
    @property
    def training(self):
        if self._training is None:
            from .training import Training
            self._training=Training(self)
        return self._training

    def now(self):
        return self.store.clock().isoformat(timespec='milliseconds')
    def today(self):
        return self.store.clock().date().isoformat()
    def lesson(self,k):
        insist(k in self.lessons,"这课的版本有变化，请到课程目录重新选择。",409)
        return self.lessons[k]
    def catalog(self):
        lessons=[]
        for l in self.lessons.values():
            stages={s:len(ids) for s,ids in l["stages"].items()}
            pool=self.pools[l['id']]
            deep=sum(bool(self.items[k].get('challenge')) for k in pool)
            lessons.append({k:v for k,v in l.items() if k not in ('variants','stages')}|dict(stages=stages,reviewCount=len(pool),deepCount=deep))
        return dict(version=self.version,books=self.pack['books'],lessons=lessons,rounds=self.rounds,training=self.training.menu,
                    sourceLessons={i:q['lesson'] for i,q in self.items.items() if q.get('track')})

    def positions(self,c):
        return {r["subject"]:r for r in rows(c,"SELECT * FROM positions")}
    def conflicts(self,c):
        return {r["book"] for r in rows(c,"SELECT * FROM books WHERE status='different'")
            if r["book"] in self.pack['books'] and self.pack['books'][r['book']]['version']==r['edition']}
    def set_position(self,c,subject,lesson):
        insist(subject in self.ordered,"学科没有找到。")
        prev=self.positions(c).get(subject)
        if lesson:
            l=self.lesson(lesson)
            insist(l["book"] not in self.conflicts(c),"已标记与实书有差异，请先核对教材。")
            insist(l['subject']==subject,"学科和课程不匹配。")
            c.execute("INSERT OR REPLACE INTO positions VALUES(?,?,?,?)",
                     (subject,l['id'],l['title'],self.version))
        else:
            c.execute("DELETE FROM positions WHERE subject=?",(subject,))
        if not prev or prev["lesson"]!=lesson:
            self.replan(c,subject)
        return self.positions(c)
    def replan(self,c,subject):
        c.execute("DELETE FROM tasks WHERE source IN ('auto','try','weak','due') AND substr(lesson,1,1)=? AND day>=?",(subject,self.today()))
    def allowed(self,subject,position):
        seq=self.ordered[subject]
        if position and position['lesson'] in seq:
            return seq[:seq.index(position['lesson'])+1]
        return []
    def eligible(self,c,subject,pos):
        blocked=self.conflicts(c)
        return [lesson for lesson in self.allowed(subject,pos) if lesson[:2] not in blocked]
    def upcoming(self,c):
        blocked=self.conflicts(c)
        positions=self.positions(c)
        result={}
        for sub,pos in positions.items():
            seq=self.ordered[sub]
            key=pos['lesson']
            if key not in seq or key[:2] in blocked:continue
            i=seq.index(key)+1
            if i<len(seq) and key[:2]==seq[i][:2] and 'preview' in self.lessons[seq[i]]['stages']:
                result[sub]=seq[i]
        return result
    def alternative(self,c,ref,when,*,exclude=()):
        # Avoid both the original question and any already chosen in today's round.
        bank=self.banks.get(ref['point'],[])
        banned={ref['item'],*exclude}
        seen={r['item']:r["last"] for r in rows(c,
          "SELECT item,MAX(updated) last FROM work WHERE point=? AND stage<>'ahead' AND (tries>0 OR finished IS NOT NULL) GROUP BY item",(ref["point"],))}
        available=[k for k in bank if k not in banned]
        insist(available,"这个知识点暂时没有其他题目。")
        return min(available,key=lambda k:(seen.get(k,''),uid(when,k,ref['id'])))
    def plan(self,day,lesson,stage,items,source="free",cycle=0,note="",task_id=None):
        l=self.lesson(lesson)
        return dict(id=task_id or uid(day,lesson,stage,cycle,items),day=day,lesson=lesson,stage=stage,
                    items=items,source=source,cycle=cycle,caption=l["title"],note=note)
    def save_task(self,c,plan):
        c.execute("""INSERT OR REPLACE INTO tasks(id,day,lesson,stage,cycle,items,caption,created,source,note)
           VALUES(:id,:day,:lesson,:stage,:cycle,:items,:caption,:created,:source,:note)""",
           {**plan,"items":compact(plan['items']),"created":self.now()})
        return plan

    def assign(self,c,day,lesson="",stage="review",amount=1,repeat=False,similar="",note="",indices=None):
        d=parse_day(day)
        insist(0<=(d-parse_day(self.today())).days<=30,"可以安排今天起 30 天内的任务。")
        if similar:
            ref=one(c,"SELECT * FROM work WHERE id=? AND (tries>0 OR level>0)",(similar,))
            insist(ref,"这道题还没有作答记录。")
            lesson=ref['lesson']
            self.lesson(lesson)
            stage="practice"
            items=[self.alternative(c,ref,day)]
            note=note or "同类新题"
        else:
            possibilities=self.lesson(lesson)['stages'].get(stage,[])
            insist(1<=amount<=len(possibilities),"请在本课可选数量内布置任务。")
            if indices is not None:
                insist(len(indices)==amount and len(set(indices))==len(indices) and
                       all(0<=v<len(possibilities) for v in indices),"请重新选择要布置的题目。")
                items=[possibilities[v] for v in sorted(indices)]
            else:items=possibilities[:amount]
        cycle=0
        if repeat:
            cycle=1+c.execute("""SELECT COALESCE(MAX(cycle),0) FROM
              (SELECT cycle FROM tasks WHERE day=? AND lesson=? AND stage=?
               UNION ALL SELECT cycle FROM work WHERE day=? AND lesson=? AND stage=?)""",
              (day,lesson,stage,day,lesson,stage)).fetchone()[0]
        plan=self.plan(day,lesson,stage,items,"parent",cycle,note,
                       uid("parent",day,lesson,stage,cycle,items))
        return self.save_task(c,plan)

    def recommend(self,c,subject,pos,day):
        allowed=self.eligible(c,subject,pos)
        if not allowed:
            if pos or SAMPLES[subject] not in self.bycode:return None
            lesson=self.bycode[SAMPLES[subject]]
            if lesson[:2] in self.conflicts(c):return None
            return self.plan(day,lesson,"review",self.lesson(lesson)['stages']['review'][:3],"try",note="试一试")
        # First pick a due mistake, then one recently helped response, then class review.
        for source,condition in [('due','m.solved IS NULL AND m.work IS NOT NULL'),
                                  ('weak',"""w.result IN ('helped','corrected','explained') AND NOT EXISTS
                                    (SELECT 1 FROM work v WHERE v.point=w.point AND v.stage<>'ahead' AND v.result='independent'
                                     AND v.finished>w.finished)""")]:
            candidates=rows(c,f"""SELECT w.* FROM work w LEFT JOIN mistakes m ON w.id=m.work
                WHERE w.subject=? AND w.day<? AND w.stage<>'ahead'
                AND NOT EXISTS (SELECT 1 FROM focus_log WHERE work=w.id) AND {condition} ORDER BY w.updated ASC""",(subject,day))
            for ref in candidates:
                if ref['lesson'] not in allowed or len(self.banks.get(ref['point'],[]))<2:continue
                last=one(c,"SELECT MAX(day) d FROM work WHERE point=? AND stage<>'ahead' AND tries>0",(ref['point'],))['d']
                if last and last>=day:continue
                extra=self.alternative(c,ref,day)
                return self.plan(day,ref['lesson'],"practice",[extra],source,note="换题再试")
        lesson=allowed[-1]
        tasks=self.lesson(lesson)['stages']['review']
        # Rotate by prior days only. A contribution from free study earlier today
        # must still qualify for today's recommendation and the parent's assignment.
        recent={r['item']:r['last'] for r in rows(c,"""SELECT item,MAX(day) last FROM work
              WHERE lesson=? AND day<? AND stage<>'ahead' AND finished IS NOT NULL GROUP BY item""",(lesson,day))}
        ordered=sorted(tasks,key=lambda k:recent.get(k,""))
        return self.plan(day,lesson,"review",ordered[:3],"auto",note="课堂复习")

    def scheduled(self,c,day,only_parent=False):
        if not only_parent and day==self.today():
            pos=self.positions(c)
            for s in SUBJECTS:
                rec=one(c,"SELECT * FROM tasks WHERE day=? AND source<>'parent' AND substr(lesson,1,1)=?",(day,s))
                if rec and not self.valid(from_task(rec)):
                    c.execute("DELETE FROM tasks WHERE id=?",(rec['id'],))
                    rec=None
                if not rec:
                    p=self.recommend(c,s,pos.get(s),day)
                    if p:
                        p["id"]=uid("rec",day,s)
                        self.save_task(c,p)
        return [self.current_plan(c,from_task(t)) for t in rows(c,"""SELECT * FROM tasks WHERE day=?
          AND (source='parent' OR ?=0)
          ORDER BY CASE source WHEN 'parent' THEN 0 WHEN 'due' THEN 1 WHEN 'weak' THEN 2 ELSE 3 END,
          CASE WHEN source='parent' THEN created ELSE NULL END, instr('cme',substr(lesson,1,1)),rowid""",(day,int(only_parent)))]

    def current_plan(self,c,p):
        # A previously assigned self-check can have a new writing list. Keep any
        # completed work with its snapshot, and replace only pending activities.
        changed=self.pack.get('superseded',{})
        def update(item):
            if item in self.items or item not in changed:return item
            w=workid(p['day'],p['stage'],p['cycle'],item)
            if one(c,"SELECT id FROM work WHERE id=? AND finished IS NOT NULL",(w,)):return item
            return changed[item]
        return {**p,'items':[update(k) for k in p['items']]}

    def item_stage(self,p,item):
        if p.get('training'):return self.training.stage(p,item)
        if p['source']=='mix':return self.origins.get(item,'practice')
        return p['stage']

    def valid(self,plan):
        if plan.get('training'):return bool(plan.get('items'))
        if plan['lesson'] not in self.lessons or not plan['items']:return False
        if plan['source']=='mix':
            book=plan.get('book','')
            if plan.get('series'):
                info=self.rounds.get(book,{}).get(plan['series'])
                return bool(info and plan['stage']=='review' and all(i in info['items'] for i in plan['items']))
            return book in self.pack['books'] and plan['stage']=='review' and all(
                k in self.items and self.items[k]['lesson'][:2]==book and
                k in self.pools[self.items[k]['lesson']] for k in plan['items'])
        return all(self.items.get(k if k in self.items else self.pack.get('superseded',{}).get(k),{}).get('lesson')==plan['lesson'] for k in plan['items'])
    def display_plans(self,c,tasks,merge=True):
        finished={r[0] for r in c.execute("SELECT id FROM work WHERE day=? AND finished IS NOT NULL",(tasks[0]['day'],))} if tasks else set()
        seen=set()
        out=[]
        for p in tasks:
            if not self.valid(p):
                if not merge:out.append({**p,"missing":True,"done":0,"total":len(p["items"])})
                continue
            items=[]
            done=0
            for item in p['items']:
                key=workid(p["day"],self.item_stage(p,item),p["cycle"],item)
                if merge and key in seen:continue
                seen.add(key)
                items.append(item)
                done+=int(key in finished)
            if items:out.append({**p,"items":items,"done":done,"total":len(items)})
        return out

    def home(self,c):
        day=self.today()
        base=self.scheduled(c,day)
        active=c.execute("SELECT 1 FROM focus_sets WHERE day=? LIMIT 1",(day,)).fetchone()
        if active or c.execute("SELECT 1 FROM focus_progress LIMIT 1").fetchone() or c.execute("SELECT 1 FROM meta WHERE name='focus:limit'").fetchone():
            tasks=self.training.home(c,base)
        else:tasks=self.display_plans(c,base)
        complete=one(c,"""SELECT COUNT(*) done,COUNT(DISTINCT substr(finished,1,10)) days,
           COUNT(DISTINCT subject) subjects,COALESCE(SUM(kind='speak'),0) spoken,
           COALESCE(SUM(kind='open'),0) hands FROM work WHERE finished IS NOT NULL AND stage<>'ahead'""")
        complete['recovered']=c.execute("SELECT COUNT(*) FROM mistakes WHERE solved IS NOT NULL").fetchone()[0]
        last=one(c,"SELECT plan FROM resume WHERE id=1 AND day=?",(day,))
        resume=None
        if last:
            plan=self.current_plan(c,json.loads(last['plan']))
            if plan.get("training"):
                view=self.training.resume(c,plan['id'])
                if view and view["done"]<view["total"]:resume=view
            elif self.valid(plan):
                if plan['source'] in ('free','retry','original','mix'):
                    view=self.display_plans(c,[plan])[0]
                    if plan.get('scope')=='class':
                        valid_range=set(self.eligible(c,plan['lesson'][0],self.positions(c).get(plan['lesson'][0])))
                        if any(self.items[k]['lesson'] not in valid_range for k in plan['items']):view=None
                else:
                    # A classroom or parent change can reuse a task ID for a different lesson.
                    view=next((p for p in tasks if p['id']==plan['id'] and p['lesson']==plan['lesson']),None)
                if view and view["done"]<view["total"]:resume=view
        today=rows(c,"SELECT lesson,stage,item,kind,result FROM work WHERE day=? AND finished IS NOT NULL AND cycle=0 AND stage<>'ahead'",(day,))
        progress={}
        reviewed={}
        deep_reviewed={}
        covered={}
        counted=set()
        for r in today:
            l=self.lessons.get(r['lesson'])
            if l and r["item"] in l["stages"].get(r["stage"],[]):
                key=r['lesson']+'/'+r['stage']
                progress[key]=progress.get(key,0)+1
            item=r['item']
            if l and item in self.pools[l['id']] and item not in counted:
                counted.add(item)
                reviewed[l['id']]=reviewed.get(l['id'],0)+1
                if self.items[item].get('challenge'):
                    deep_reviewed[l['id']]=deep_reviewed.get(l['id'],0)+1
        for (item,) in c.execute("SELECT DISTINCT item FROM work WHERE finished IS NOT NULL AND stage<>'ahead'"):
            q=self.items.get(item)
            if q and 'answer' in q:
                covered[q['lesson']]=covered.get(q['lesson'],0)+1
        return dict(day=day,tasks=tasks,resume=resume,stats=complete,progress=progress,reviewed=reviewed,
                    roundResults={r['item']:r['result'] for r in today if self.items.get(r['item'],{}).get('track')},
                    coverage=covered,deepReviewed=deep_reviewed,conflicts=sorted(self.conflicts(c)),
                    pending=c.execute("SELECT COUNT(*) FROM mistakes WHERE solved IS NULL").fetchone()[0],
                    positions={s:p['lesson'] for s,p in self.positions(c).items()},upcoming=self.upcoming(c),version=self.version)

    def study(self,c,lesson="",stage="review",task="",mistake="",original="",resume=False,mix="",scope="book",mode="mix",limit=5,series="",training=None):
        day=self.today()
        if training is not None:
            return self.training.start(c,self.training.free(c,training))
        if task and c.execute("SELECT 1 FROM focus_sets WHERE id=?",(task,)).fetchone():
            return self.training.start(c,task)
        if resume:
            p=self.home(c)["resume"]
            insist(p,"这一组已经完成，请返回今天看看。",409)
            if p.get('training'):return self.training.start(c,p['id'])
            if p['source'] not in ('retry','free','original','mix'):
                p=next((t for t in self.home(c)['tasks'] if t["id"]==p['id']),None)
                insist(p,"今天的任务调整了，请返回今天看看。",409)
        elif mix:
            from .revision import choose
            p=choose(self,c,mix,scope,mode,limit,series)
        elif original:
            ref=one(c,"SELECT w.* FROM work w JOIN mistakes m ON m.work=w.id WHERE w.id=?",(original,))
            if ref and ref['item'].startswith('sp') and (ref['item'] in self.training.bank.cards or ref['item'] in self.training.sheets(c)):
                v=self.training.bank.cards.get(ref['item']) or self.training.sheets(c)[ref['item']]
                plan=self.plan(ref['day'],ref['lesson'],ref['stage'],[ref['item']],'original',ref['cycle'])
                plan.update(training=v.topic,caption=v.lane)
                return dict(plan=plan,questions=[self.question(c,original)])
            insist(ref and ref['item'] in self.items,"课程已有变动，请从错题本回顾原来的记录。",409)
            p=self.plan(ref['day'],ref['lesson'],ref['stage'],[ref['item']],"original",ref['cycle'],note="接着做原题")
        elif mistake:
            m=one(c,"SELECT w.* FROM work w JOIN mistakes m ON w.id=m.work WHERE w.id=?",(mistake,))
            insist(m,"这道错题没有找到。")
            l=self.lesson(m["lesson"])
            options=self.training.retry_choices(c,mistake)
            if options is not None:return self.training.retry(c,mistake,options)
            # Pick one fresh prompt per original mistake per day, including across devices.
            tag='retry:'+uid(day,mistake)
            fixed=c.execute("SELECT value FROM meta WHERE name=?",(tag,)).fetchone()
            if fixed and fixed[0] in self.items:
                variant=fixed[0]
            else:
                variant=self.alternative(c,m,day)
                c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(tag,variant))
            p=self.plan(day,l["id"],"practice",[variant],"retry",note="换题再试")
        elif task:
            p=next((t for t in self.home(c)['tasks'] if t["id"]==task),None)
            insist(p,"今天的安排有变化，返回后刷新一下。",409)
        else:
            l=self.lesson(lesson)
            insist(stage in l["stages"],"没有找到这个活动。")
            p=self.plan(day,lesson,stage,l["stages"][stage])
        now=self.now()
        result=[]
        for item in p["items"]:
            w=workid(p["day"],self.item_stage(p,item),p["cycle"],item)
            if item not in self.items:
                result.append(self.question(c,w))
                continue
            q=self.items[item]
            origin=self.lessons[q['lesson']]
            c.execute("""INSERT OR IGNORE INTO work
              (id,day,stage,cycle,item,lesson,subject,point,skill,kind,caption,version,snapshot,opened,updated)
              VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (w,p["day"],self.item_stage(p,item),p["cycle"],item,origin['id'],origin['subject'],q['point'],q['skill'],q['kind'],
               origin['title'],self.version,compact(q),now,now))
            if p['source'] in ('retry','due','weak') or p['source']=='parent' and item not in self.lessons[p['lesson']]['stages'].get(p['stage'],[]):
                c.execute("INSERT OR IGNORE INTO meta VALUES(?,?)",('transfer:'+w,day))
            result.append(self.question(c,w))
        if not all(q["result"] for q in result):
            c.execute("INSERT OR REPLACE INTO resume VALUES(1,?,?,?)",(day,compact(p),now))
        return dict(plan=p,questions=result)

    def question(self,c,w):
        work=one(c,"SELECT * FROM work WHERE id=?",(w,))
        insist(work,"找不到这次练习，请重新进入课程。",404)
        q=json.loads(work["snapshot"])
        level=work["level"]
        done=work["result"]
        show=done or level>=3 or q["kind"] in ("open","speak")
        last=one(c,"SELECT answer FROM attempts WHERE work=? ORDER BY num DESC LIMIT 1",(w,))
        out={k:v for k,v in q.items() if k not in ('answer','hints','hintArt','resultArt','why')}
        if level<2 and not done:out.pop('hintSound',None)
        if q['kind']=='parts' and last and level and not show:
            out['revise']=[i for i,(v,w) in enumerate(zip(last['answer'].split(' ｜ '),q['answer'].split(' ｜ '))) if v!=w]
        if level>0 and level<3 and not done:
            out["hint"]=q["hints"][level-1]
        if show:
            out.update(why=q['why'],answer=q.get('answer'))
        if (done or level>=3) and q.get("resultArt"):
            out["art"]=q["resultArt"]
        elif level>=2 and q.get("hintArt"):
            out["art"]=q["hintArt"]
        if q.get('listen') and not show:
            out["skill"]=q["skill"].split(' · ')[0]
            out["audio"]=[dict(lang=a['lang'],src=a["src"]) for a in q["audio"]]
        if one(c,"""SELECT id FROM tutor_docs WHERE kind IN ('explain','judge')
                 AND state<>'superseded' AND json_extract(data,'$.work')=? LIMIT 1""",(w,)):
            out['hasCoach']=True
        if q['kind']=='open' and not done:
            from .router import preferences,FLASH
            with self.store.connect(True) as auth:
                pref=preferences(auth)
                if pref['enabled'] and pref['caps'].get(FLASH,{}).get('text'):out['selfRate']=True
        if out.get('selfRate') and not done:
            out.pop('answer',None)
            out['why']='自己先试一试，再打开答案核对。'
            out.pop('checkText',None)
            out.pop('solutionClip',None)
            out.pop('model',None)
            out.pop('samples',None)
        from .companion import paper
        if paper(q) and not done:
            out['paper']=True
            for key in ('answer','why','checkText','model','solutionClip','samples','hint','hintSound'):out.pop(key,None)
            out['audio']=[dict(lang=a['lang'],src=a['src']) for a in q.get('audio',[])]
        return {**out,"work":w,"last":last['answer'] if last else None,"result":done,"tries":work["tries"],
                "level":level,"revision":work["tries"]*10+level+int(bool(done))*1000}

    @staticmethod
    def normalize_answer(q,answer):
        if q["kind"]=="choice":
            insist(answer in q["options"],"先选一个答案。")
        elif q["kind"]=="order":
            insist(sorted(answer.split(" → "))==sorted(q['options']),"请完成全部排序。")
        elif q["kind"]=="parts":
            parts=answer.split(' ｜ ')
            insist(len(parts)==len(q['fields']),"每一处都要回答哦。")
            for i,field in enumerate(q['fields']):
                if field['options']:
                    insist(parts[i] in field['options'],"请从本题的选项里选。")
                else:
                    insist(parts[i].isascii() and parts[i].isdigit() and len(parts[i])<=5,"在空格里填数字。")
                    parts[i]=str(int(parts[i]))
            answer=' ｜ '.join(parts)
        elif q["kind"]=="number":
            insist(answer.isascii() and answer.isdigit() and len(answer)<=5,"请输入数字。")
            answer=str(int(answer))
        return answer

    def event(self,c,id,work,revision,how,answer="",solo=False,*,exam=False):
        key=uid(work,revision,how,answer,solo)
        existing=one(c,"SELECT * FROM receipts WHERE id=?",(id,))
        if existing:
            insist(existing["payload"]==key,"这次提交的内容发生了变化，请刷新。",409)
            return dict(question=self.question(c,work),status="replayed")
        row=one(c,"SELECT * FROM work WHERE id=?",(work,))
        insist(row,"找不到本次练习，记录可能已经还原。请重新打开课程。",404)
        if row["result"] or revision!=row["tries"]*10+row["level"]:
            return dict(question=self.question(c,work),status="changed")
        q=json.loads(row["snapshot"])
        now=self.now()
        level=row["level"]
        tries=row["tries"]
        done=None
        objective=q["kind"] not in ("open","speak")
        if how=="finish":
            insist(not objective or level>=3,"请先试着做这道题。")
            done="explained" if objective else q["kind"]
        elif how=="help":
            insist(objective and level<3,"这道题已经给出了完整的示范。")
            level+=1
        else:
            insist(how=="try" and objective and level<3,"请按题目要求完成活动。")
            answer=self.normalize_answer(q,answer)
            last=one(c,"SELECT answer FROM attempts WHERE work=? ORDER BY num DESC LIMIT 1",(work,))
            insist(not last or last['answer']!=answer,"这次和上次一样，换个答案再试试。")
            correct=answer==q["answer"]
            tries+=1
            c.execute("INSERT INTO attempts VALUES(?,?,?,?,?,?,?)",(id,work,answer,int(correct),level,now,tries))
            if correct:
                done="helped" if level else "independent" if tries==1 else "corrected"
            else:
                if row['stage']!='ahead':c.execute("INSERT OR IGNORE INTO mistakes(work,opened) VALUES(?,?)",(work,now))
                if exam:done='explained'
                else:level=min(3,level+1) if level or tries>1 or not solo else 0
        if level>row['level']:
            c.execute("INSERT INTO guidance VALUES(?,?,?,?)",(work,level,"request" if how=="help" else "miss",now))
        c.execute("UPDATE work SET level=?,tries=?,result=?,finished=?,updated=? WHERE id=?",
                  (level,tries,done,now if done else None,now,work))
        tagged=c.execute("SELECT 1 FROM focus_log WHERE work=?",(work,)).fetchone()
        if done and (tagged or c.execute("SELECT 1 FROM focus_progress LIMIT 1").fetchone()):
            self.training.finish(c,row,done,answer)
        if done=="independent" and not tagged and row['stage']!='ahead':
            # Other questions in the same initial set are not a later review.
            # A new day, another practice set or an explicit new variant is.
            transfer=bool(one(c,"SELECT 1 FROM meta WHERE name=?",('transfer:'+work,)))
            c.execute("""UPDATE mistakes SET solved_by=?,solved=? WHERE solved IS NULL AND work IN
             (SELECT id FROM work WHERE point=? AND item<>? AND NOT EXISTS
                (SELECT 1 FROM focus_log WHERE work=work.id) AND (day<? OR stage<>? OR cycle<>? OR ?=1))""",
             (work,now,row['point'],row['item'],row['day'],row['stage'],row['cycle'],int(transfer)))
        c.execute("INSERT INTO receipts VALUES(?,?,?)",(id,key,compact(dict(work=work,at=now))))
        return dict(question=self.question(c,work),status="saved")

    def mistakes(self,c):
        out=[]
        for r in rows(c,"""SELECT w.*,m.opened mistake_at,m.solved FROM work w JOIN mistakes m ON m.work=w.id
          ORDER BY (m.solved IS NULL) DESC,m.opened DESC"""):
            q=json.loads(r['snapshot'])
            skill=r['skill']
            audio=q.get('audio',[])
            if q.get('listen') and not r['finished']:
                skill=skill.split(' · ')[0]
                audio=[{'lang':a['lang'],'src':a['src']} for a in audio]
            focused=self.training.retry_choices(c,r['id'])
            alternative=bool(focused) if focused is not None else len(self.banks.get(r['point'],[]))>1
            out.append(dict(id=r['id'],lesson=r['lesson'],subject=r['subject'],skill=skill,caption=r['caption'],
                  revision=r['tries']*10+r['level']+int(bool(r['result']))*1000,level=r['level'],
                  hasCoach=bool(one(c,"SELECT id FROM tutor_docs WHERE kind='explain' AND json_extract(data,'$.work')=? LIMIT 1",(r['id'],))),
                  day=r['mistake_at'][:10],solved=r['solved'],tries=r['tries'],prompt=q['prompt'],body=q.get("body"),
                  audio=audio,why=q['why'] if r['finished'] else "",art=q.get("resultArt",q.get("art")) if r['finished'] else q.get("art"),
                  result=r['result'],available=alternative,original=r['item'] in self.items or r['item'] in self.training.bank.cards or r['item'].startswith('spai'),stage=r['stage']))
        return out

