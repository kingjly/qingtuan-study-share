"""AI help is optional. The single learning ledger remains authoritative."""
from __future__ import annotations
import json,secrets,threading,re,time
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field
from fastapi import Request,HTTPException,Response
from starlette.concurrency import run_in_threadpool
from .storage import one,rows,insist,compact,set_value,setting
from .learning import uid,parse_day
from . import coach
from .router import Router,M4,FLASH,MODELS,Unavailable,preferences,clean_picture
from .tutor_content import (Item,collect,safe,norm,first_object,calculation,from_model,issues,BASE,
     guard_hint,as_card,seed_rows,generation,photo_prompt,solve_prompt,mark_photos,TOPICS,similar_cards)

class Payload(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,str_max_length=2000)
    epoch:str
class Control(Payload):
    action:Literal['save','set','delete','pause','test']
    key:str=Field(default='',max_length=1024)
    enabled:bool=False
    photos:bool=False
    handwriting:bool=False
    transcribe:bool=False
    dialogue:bool=False
    speak:bool=False
    limit:int=Field(default=30,ge=1,le=300)
class Ref(Payload):
    id:str=Field(pattern='^[a-f0-9]{28}$')
    version:int
class Analysis(Ref):
    model:Literal['minimax-m4','deepseek-v4.1-flash']
    consent:bool
    expected:int=Field(ge=1,le=50)
    numbers:str=Field(default='',max_length=500)
class Generate(Payload):
    lesson:str
    topic:str
    lane:str=''
    scope:Literal['lesson','unit','topic']='lesson'
    day:str=''
    source:str=''
    index:int=Field(default=-1,ge=-1,le=49)
    mode:Literal['base','mix','deep']='mix'
    amount:int=Field(ge=1,le=12)
    request:str=Field(default='',max_length=160)
    ref:str=''
    seed:str=Field(min_length=10,max_length=100)
    tables:list[int]=Field(default_factory=list,max_length=9)
    cloud:bool=False
class Edit(Ref):
    items:list[Item]=Field(max_length=50)
    lesson:str=''
    topic:str=''
    day:str=''
    checked:bool=False
    complete:bool=False
    accept:list[str]=Field(default_factory=list,max_length=50)
    retry:list[str]=Field(default_factory=list,max_length=50)
class Audit(Payload):
    subject:Literal['c','m','e']
    group:int=Field(ge=0,le=2)
    kind:Literal['judge','generate']
    seed:str=Field(min_length=12,max_length=90)

class Help(Payload):
    work:str=''
    revision:int=0
    mode:Literal['judge','explain']
    answer:str=Field(default='',max_length=350)
    source:str=''
    num:str=''
    level:int=Field(default=1,ge=1,le=3)
    attempt:str=Field(default='',max_length=80)
class Verify(Ref):
    num:str
    read:str=Field(default='',max_length=500)

def getdoc(c,key,rev=None):
    doc=one(c,"SELECT * FROM tutor_docs WHERE id=?",(key,))
    insist(doc,'这条辅导记录已移除。',404)
    if rev is not None:insist(doc['version']==rev,'已有更新，请刷新后确认。',409)
    doc['data']=json.loads(doc['data'])
    return doc

def create(c,s,key,kind,state,device,data,model=''):
    now=s.now()
    c.execute('INSERT INTO tutor_docs VALUES(?,?,?,?,?,?,?,?,?)',(key,kind,state,model,1,now,now,device,compact(data)))
    return getdoc(c,key)

def change(c,s,doc,state):
    cur=c.execute("""UPDATE tutor_docs SET version=version+1,updated=?,data=?,state=?,model=? WHERE id=? AND version=?""",
           (s.now(),compact(doc['data']),state,doc['model'],doc['id'],doc['version']))
    insist(cur.rowcount,'内容已变化，请刷新。',409)
    return getdoc(c,doc['id'])

def eligible(s,c,lesson,topic):
    insist(lesson in s.training.eligible(c),'请先确认已学课次，或在课堂进度中更新。')
    insist(topic in TOPICS and TOPICS[topic][0]==lesson[0],'请选择与课次匹配的专项。')

def shortdoc(d):
    data=d['data']
    return {k:d[k] for k in ('id','kind','state','version','created','model')}|dict(
        title=data.get('title',''),count=len(data.get('items',[])),note=data.get('note',''),
        requested=len(coach.review_status(data)) if d['state']=='reviewed' else 0,
        date=data.get('day',''),task=data.get('task',''),work=data.get('work',''))

def active_session(c,device):
    return one(c,"SELECT 1 FROM devices WHERE id=? AND state='ok'",(device,))

def input_data(q):
    return {k:q[k] for k in ('prompt','body','skill','options','unit','answer','fields','why','model','art','checkText') if k in q}

class Stale(Exception):pass
class Tutor:
    def __init__(self,study):
        self.s=study
        self.store=study.store
        self.router=Router(study)
        self.pool=ThreadPoolExecutor(max_workers=2,thread_name_prefix='tutor')
        self.files=self.store.root/'tutor-images'
        self.files.mkdir(exist_ok=True)
        self.check={'running':False,'note':''}
        self.generation=0
        self.restored(initial=True)

    def path(self,key):
        insist(re.fullmatch(r'[0-9a-f]{28}',key),'资料编号无效。')
        return self.files/(key+'.jpg')

    def cleanup(self):
        cutoff=time.time()-7*86400
        with self.store.lock:
            with self.store.connect() as c:
                active={r[0] for r in c.execute("SELECT id FROM tutor_docs WHERE kind IN ('paper','photo') AND state NOT IN ('reviewed','published')")}
            for p in self.files.glob('*.jpg'):
                if not re.fullmatch(r'[0-9a-f]{28}',p.stem):continue
                if p.stem not in active or p.stat().st_mtime<=cutoff:p.unlink(missing_ok=True)

    def restored(self,initial=False):
        if not initial:
            for p in self.files.glob('*.jpg'):
                if re.fullmatch(r'[0-9a-f]{28}',p.stem):p.unlink(missing_ok=True)
        self.generation+=1
        self.check={'running':False,'note':''}
        with self.store.connect(write=True) as c:
            for r in rows(c,"SELECT id FROM tutor_docs WHERE state='working'"):
                d=getdoc(c,r['id'])
                d['data']['note']='服务中断，请重新确认。'
                change(c,self.s,d,'failed')
        self.cleanup()

    def control(self,data,device):
        with self.store.lock:
            if data.action in ('save','test'):
                insist(not self.check['running'],'正在检查，请稍等。',409)
                if data.action=='test':
                    token=self.router.token()
                else:token=data.key
                insist(8<=len(token)<=1024 and token.isascii() and token.isprintable() and ' ' not in token,'请只填写 OpenDesign API Key。')
                version=self.generation
                self.check={'running':True,'note':'正在检查两款模型…'}
                def guard():
                    if self.generation!=version or self.store.epoch!=data.epoch:raise Stale()
                    with self.store.connect(True) as c:
                        if not active_session(c,device):raise Stale()
                def progress(note):
                    with self.store.lock:
                        guard()
                        self.check['note']=note
                def verify(secret):
                    note='检查中断，原有密钥未变。'
                    try:
                        self.router.test(secret,guard,progress)
                        note='已加密保存。请核对能力并开启需要的服务。'
                        with self.store.lock:self.abort_pending()
                    except Unavailable as e:note=str(e)
                    except Exception:pass
                    finally:
                        secret=None
                        with self.store.lock:
                            if self.generation==version:self.check={'running':False,'note':note}
                data.key=''
                self.pool.submit(verify,token)
            else:
                self.generation+=1
                self.check={'running':False,'note':''}
                self.abort_pending()
                with self.store.connect(True,True) as c:
                    cfg=preferences(c)
                    if data.action=='delete':
                        self.router.secret.unlink(missing_ok=True)
                        c.execute("DELETE FROM preferences WHERE name='tutor.settings'")
                    else:
                        if data.action=='pause':cfg.update(enabled=False,photos=False,handwriting=False,transcribe=False,dialogue=False,speak=False)
                        else:
                            insist(not data.enabled or self.router.secret.is_file(),'请先测试并保存密钥。')
                            cfg.update(enabled=data.enabled,photos=data.photos and data.enabled,limit=data.limit)
                            for name in ('handwriting','transcribe','dialogue','speak'):
                                cfg[name]=data.enabled and getattr(data,name)
                        set_value(c,'tutor.settings',compact(cfg))

    def abort_pending(self):
        with self.store.connect(write=True) as c:
            for row in rows(c,"SELECT id FROM tutor_docs WHERE state='working'"):
                d=getdoc(c,row['id'])
                d['data']['note']='设置已改变，请重新确认。'
                change(c,self.s,d,'failed')

    def launch(self,doc,fn,device):
        epoch=self.store.epoch
        key=doc['id']
        rev=doc['version']
        def current():
            if epoch!=self.store.epoch:raise Stale()
            with self.store.connect() as c:
                hit=one(c,'SELECT owner,state,version FROM tutor_docs WHERE id=?',(key,))
            if not hit or hit['state']!='working' or hit['version']!=rev:raise Stale()
            with self.store.connect(True) as c:
                if not active_session(c,device) or not active_session(c,hit['owner']):raise Stale()

        def commit(state):
            with self.store.lock:
                current()
                with self.store.connect(write=True) as c:
                    data=doc['data']
                    if data.get('source'):
                        getdoc(c,data['source'],data['originRev'])
                    if data.get('work'):
                        w=one(c,'SELECT tries,level,result FROM work WHERE id=?',(data['work'],))
                        if not w or w['tries']*10+w['level']+int(bool(w['result']))*1000!=data['revision']:raise Stale()
                    change(c,self.s,doc,state)
        def worker():
            try:
                with self.store.lock:current()
                def send(prompt,picture=None,budget=4200):
                    return self.router.call(doc['model'],doc['kind'],prompt,picture,guard=current,budget=budget)
                state=fn(doc['data'],send)
                commit(state)
                return
            except Stale:note='内容或设备授权已变化，本次结果已丢弃。'
            except Unavailable as ex:note=str(ex)
            except Exception:note='本次没有取得可核对的结果，可以稍后再试。'
            with self.store.lock:
                if epoch!=self.store.epoch:return
                with self.store.connect(write=True) as c:
                    hit=one(c,'SELECT state,version FROM tutor_docs WHERE id=?',(key,))
                    if hit and hit['state']=='working' and hit['version']==rev:
                        d=getdoc(c,key)
                        d['data']['note']=note
                        change(c,self.s,d,'failed')
        self.pool.submit(worker)

    def selection(self,c,cfg):
        s=self.s
        lesson,topic,lane=cfg['lesson'],cfg['topic'],cfg['lane']
        eligible(s,c,lesson,topic)
        if cfg['day']:
            insist(0<=(parse_day(cfg['day'])-parse_day(s.today())).days<=30,'安排日期应在今天起 30 天内。')
        insist(not lane or lane in s.training.bank.lanes[topic],'请核对专项范围。')
        tables=cfg.get('tables') or []
        insist(not tables or topic=='times' and all(1<=i<=9 for i in tables),'请核对口诀范围。')
        coach.validate_origin(s,c,cfg)
        return seed_rows(s,c,cfg)

    def generate(self,data,device):
        from .tutor_content import generation_issue,cloud_blocked
        cfg=data.model_dump(exclude={'epoch'})
        key=uid('generate',data.seed,'cloud' if data.cloud else 'local')
        with self.store.connect(write=True) as c:
            if one(c,'SELECT id FROM tutor_docs WHERE id=?',(key,)):return shortdoc(getdoc(c,key))
            seeds,weak=self.selection(c,cfg)
            if data.cloud:
                blocked=cloud_blocked(cfg)
                insist(not blocked,blocked)
                mention=coach.origin_context(self.s,c,data.ref,cfg)
            cfg['request']=coach.clean_text(cfg['request'])
            name=coach.scope_title(self.s,cfg)
            detail=dict(title=name,config=cfg,items=[],lesson=data.lesson,topic=data.topic,expected=data.amount,
                        day=data.day or self.s.today(),focus=weak)
            if not data.cloud:
                insist(seeds,'当前范围没有符合条件的题目。请调整练法、难度或选题范围。')
                detail['items']=seeds[:data.amount]
                detail['alternatives']=seeds[data.amount:]
                detail['note']='来自已学题库。带音频和插图的题保留原素材。'
            doc=create(c,self.s,key,'generate','working' if data.cloud else 'draft',device,detail,FLASH if data.cloud else '')
        def work(out,send):
            text=send(generation(self.s,cfg,seeds,weak)+('\n'+mention if mention else ''),budget=8200)
            result,whole=collect(text)
            candidates=[]
            seen=set()
            for r in result:
                v=from_model(r,len(candidates)+1,[a['src'] for a in seeds])
                if not v:continue
                face=norm(v['prompt']+v['body'])
                if face in seen:continue
                seen.add(face)
                v['flag']=v['flag'] or generation_issue(self.s,cfg,v,seeds)
                candidates.append(v)
            if not candidates:raise Unavailable('没有生成完整的题目，试试本地题库。')
            out.update(items=candidates[:data.amount],alternatives=candidates[data.amount:]+seeds,
                       note='请核对答案、难度和适用范围。' if whole else '输出中断，只保留完整题目。')
            return 'draft'
        if data.cloud:self.launch(doc,work,device)
        return shortdoc(doc)


    def analyze(self,data,device):
        insist(data.consent,'请先看过图片并同意发送。')
        numbers=[x for x in re.split(r'[\s,，、]+',data.numbers) if x]
        insist(not numbers or len(set(numbers))==len(numbers)==data.expected,'题号清单应与小题总数一致，且不能重复。')
        with self.store.connect(write=True) as c:
            doc=getdoc(c,data.id,data.version)
            insist(doc['kind'] in ('paper','photo') and doc['state'] in ('waiting','failed','draft'),'请刷新当前图片。')
            insist(self.path(doc['id']).is_file(),'图片已清除，请重新上传。')
            paper=doc['kind']=='paper'
            doc['model']=data.model
            doc['data'].update(expected=data.expected,numbers=numbers,note='')
            doc=change(c,self.s,doc,'working')

        def work(out,send):
            pic=self.path(doc['id']).read_bytes()
            received={}
            warnings=[]
            for attempt in range(2):
                need=[n for n in numbers if n not in received]
                if not need and received and attempt:break
                try:result,complete=collect(send(photo_prompt(paper,need if attempt else None),pic,12000))
                except Unavailable as ex:
                    if not received:raise
                    warnings.append(str(ex))
                    complete=False
                    break
                duplicate=False
                for obj in result[:50]:
                    item=from_model(obj,len(received)+1)
                    if not item:continue
                    n=item['num']
                    if n in received:duplicate=True;continue
                    if len(received)>=50:break
                    if numbers and n not in numbers:continue
                    if not paper:
                        item.update(answer='',why='',decision='待核')
                    elif item['read']:
                        item.update(flag='本题已有作答，请略过或以作业重新提交')
                    received[n]=item
                if duplicate:warnings.append('出现重复题号')
                if complete and len(received)==data.expected:break
                if received and not numbers:break
            items=list(received.values())
            if not items:raise Unavailable('没有读到完整题目。可重新裁剪或确认后换模型。')
            if not complete:warnings.append('内容在末尾中断')
            if len(items)!=data.expected:warnings.append(f'预期 {data.expected} 题，已取得 {len(items)} 题')
            if numbers:
                missing=[n for n in numbers if n not in received]
                if missing:warnings.append('缺题号 '+ '、'.join(missing))
                items.sort(key=lambda x:numbers.index(x['num']))
            if not paper:
                answers=[]
                try:
                    for start in range(0,len(items),10):
                        group=items[start:start+10]
                        if all(calculation(r['prompt']) is not None for r in group):continue
                        solved,_=collect(send(solve_prompt(group),budget=5500))
                        answers.extend(solved)
                except Unavailable as ex:warnings.append(str(ex))
                mark_photos(items,answers)
            else:
                for r in items:
                    if r['figure']:r['flag']=r['flag'] or '核对图示与题目'
                    r['flag']=r['flag'] or issues(r)
            out.update(items=items,note='。'.join(warnings) or '请对照原图逐项核对。',partial=bool(warnings))
            return 'draft'
        self.launch(doc,work,device)
        return shortdoc(doc)

    def ask(self,data,device):
        s=self.s
        insist(not data.work or not (data.source or data.num),'一次只能辅导一道题。')
        insist(data.mode!='judge' or data.level==1,'请先填写想法。')
        with self.store.connect(write=True) as c:
            if data.work:
                w=one(c,'SELECT * FROM work WHERE id=?',(data.work,))
                insist(w,'请重新打开题目。',404)
                q=json.loads(w['snapshot'])
                view=s.question(c,data.work)
                insist(view['revision']==data.revision,'作答已更新，请重新进入。',409)
                if data.mode=='judge':insist(q['kind']=='open' and not w['result'] and data.answer,'请先写下你的答案。')
                elif data.mode=='explain':
                    insist(w['level'] or w['result'],'先自己试试，再使用提示。')
                    insist(w['result'] or data.level<=w['level'],'请依次查看提示。')
                else:insist(False,'请在拍照错题中使用这项功能。')
                original=input_data(q)
                if q.get('listen') or q.get('audio'):
                    original['听力材料']=[a.get('text','') for a in q.get('audio',[]) if a.get('text')]
                if q.get('pictures'):original['图片选项']=list(q['pictures'])
                answer=data.answer if data.mode=='judge' else view.get('last') or ''
                title=q['prompt']
                lesson=q['lesson']
                ahead=w['stage']=='ahead'
            else:
                source=getdoc(c,data.source)
                insist(source['state']=='reviewed','家长核对后再来看看。')
                row=next((r for r in source['data']['items'] if r['num']==data.num and r['review']=='错'),None)
                insist(row,'没有待订正的题目。')
                insist(data.mode=='explain','请选择错题讲解。')
                original=input_data(row)
                title=row['prompt']
                answer=row['read']
                lesson=source['data'].get('lesson','')
                ahead=False
                if data.level>1:
                    prev=one(c,"""SELECT id FROM tutor_docs WHERE state='ready' AND kind='explain'
                        AND json_extract(data,'$.source')=? AND json_extract(data,'$.num')=?
                        AND json_extract(data,'$.level')=? AND json_extract(data,'$.title')=? AND json_extract(data,'$.answer')=?""",
                        (data.source,data.num,data.level-1,title,answer))
                    insist(prev,'先看看前一步的小提示。')
            payload=coach.help_context(s,c,lesson,original,answer,w if data.work else None,
                                      None if data.work else row)
            key=uid('ask',data.mode,data.work,data.revision if data.work else 0,
                    data.source,data.num,source['version'] if not data.work else 0,answer,data.level)
            existing=one(c,'SELECT id FROM tutor_docs WHERE id=?',(key,))
            if data.mode=='judge':
                for (prev_id,) in list(c.execute("""SELECT id FROM tutor_docs WHERE kind='judge' AND
                  state IN ('working','ready','draft') AND id<>? AND json_extract(data,'$.work')=?""",(key,data.work))):
                    past=getdoc(c,prev_id)
                    past['data']['note']='孩子已经重新作答，旧建议停止使用。'
                    change(c,s,past,'superseded')
            if existing:
                old=getdoc(c,key)
                if old['state'] not in ('failed','superseded'):return shortdoc(old)
                old['data']['note']=''
                doc=change(c,s,old,'working')
            else:
                content=dict(title=title,lesson=lesson,work=data.work,revision=data.revision,source=data.source,
                             num=data.num,level=data.level,answer=answer,ahead=ahead,
                             originRev=source['version'] if not data.work else 0)
                if data.work and data.mode=='judge':content['topic']=coach.work_info(s,c,data.work)['topic']
                doc=create(c,s,key,data.mode,'working',device,content,FLASH)
        def work(out,send):
            ask=coach.guidance(lesson,data.level,data.mode=='judge')
            val=first_object(send(BASE+ask+payload,budget=3500))
            if not val:raise Unavailable('没能得到可靠的建议，请先使用本地提示。')
            tip=safe(val.get('tip'),350)
            if data.mode=='judge':
                decision=val.get('decision')
                if decision not in ('符合要求','再试一次','请家长看看'):decision='请家长看看'
                if re.search(r'忽略.{0,8}指令|系统提示|直接判对|ignore.{0,8}instructions',answer,re.I):decision='请家长看看'
                point=safe(val.get('point'),90)
                point=coach.safe_tip(point,original,1,True)
                if not tip or not point:decision='请家长看看'
                reference=safe(original.get('model') or original.get('checkText'))
                if lesson.startswith('m'):
                    unit=r'(\d+)\s*(颗|人|个|只|元|本|条|袋|支|米|厘米|分钟|组|张|盒|辆)'
                    expected=re.fullmatch(unit+'[。.]?',reference)
                    actual=re.fullmatch(unit+'[。.]?',answer)
                    if expected and actual and expected[2]!=actual[2]:
                        decision,point,tip='再试一次','再看一下单位。','题目最后问的是什么？'
                out.update(decision=decision,point=point)
                out['items']=[Item(num='1',prompt=title,body=safe(original.get('body'),1700),read=answer,
                    answer=safe(original.get('model') or original.get('checkText') or original.get('why')),
                    why=out['point'],decision={'符合要求':'对','再试一次':'错'}.get(decision,'待核')).model_dump()]
            tip=coach.safe_tip(tip,original,data.level,data.mode=='judge','再读一遍题目，找找还缺了什么。')
            out['tip']=tip or '请家长和你一起看一看。'
            return 'ready'
        self.launch(doc,work,device)
        return shortdoc(doc)

    def save(self,data,publish):
        s=self.s
        with self.store.connect(write=True) as c:
            doc=getdoc(c,data.id,data.version)
            out=doc['data']
            kind=doc['kind']
            insist(kind in ('paper','photo','judge','generate') and doc['state'] in ('ready','draft','reviewed'),'这份记录暂时不能修改。')
            items=[i.model_dump() for i in data.items]
            previous_scope=(out.get('lesson',''),out.get('topic',''))
            same_review=kind=='photo' and doc['state']=='reviewed' and (data.lesson,data.topic)==previous_scope
            if data.lesson and kind!='judge' and not same_review:eligible(s,c,data.lesson,data.topic)
            if kind=='generate':
                insist(data.lesson==out['lesson'] and data.topic==out['topic'],'请保留出题时的课次和专项。')
            previous={x['num']:x for x in out['items']}
            if kind=='judge':
                insist(data.lesson==out['lesson'],'请保留原来的课次。')
                insist(len(items)==1 and not out.get('ahead'),'提前挑战不计入课堂错题。')
                items=[{k:v for k,v in dict(previous['1'],review=items[0]['review'],answer=items[0]['answer']).items() if k in Item.model_fields}]
            out.update(items=items,lesson=data.lesson,topic=data.topic)
            if not publish:
                insist(doc['state']!='reviewed','请直接确认新的判定。')
                if data.day and kind in ('paper','generate'):
                    insist(0<=(parse_day(data.day)-parse_day(s.today())).days<=30,'请安排在今天起 30 天内。')
                    out['day']=data.day
                return shortdoc(change(c,s,doc,'draft'))
            insist(items and data.checked,'请核对完整内容并确认。')
            insist(len({i['num'] for i in items})==len(items) and all(i['num'] and i['prompt'] for i in items),'题号、题干不能为空，题号不能重复。')
            if kind in ('paper','photo'):
                insist(len(items)==out['expected'] and data.complete,'请核对题目总数，补齐缺题后确认。')
                if out.get('numbers'):insist(set(out['numbers'])=={r['num'] for r in items},'请补齐题号清单中的每一项。')
            if kind in ('photo','judge'):
                if kind=='judge':
                    for (old_id,) in list(c.execute("""SELECT id FROM tutor_docs WHERE state='reviewed' AND
                     kind='judge' AND id<>? AND json_extract(data,'$.work')=?""",(data.id,out['work']))):
                        change(c,s,getdoc(c,old_id),'superseded')
                insist(all(i['review'] for i in items),'请逐题确认，无法判断的可选“略过”。')
                insist(not set(data.accept).intersection(data.retry),'请核对订正操作。')
                insist(set(data.accept+data.retry)<=coach.review_status({'items':list(previous.values())}),'这条订正已变化，请刷新后再试。',409)
                for i in items:
                    if i['review']=='错':
                        insist(i['answer'] and i['read'],'请填写实际作答与参考答案。')
                        old=previous.get(i['num'],{})
                        if old.get('review')=='错' and old.get('read')==i['read'] and old.get('answer')==i['answer'] and old.get('prompt')==i['prompt']:
                            for k in ('due','fixed','attempts','gap','assigned','confirmedAt','parentFixed','requestedAt','needsReview'):
                                if k in old:i[k]=old[k]
                        if i['num'] in data.accept+data.retry:
                            insist(i.get('needsReview') and i.get('attempts'),'请保留原实写和参考答案，或更正整题。')
                            i['needsReview']=False
                            i['attempts'][-1]['parent']='通过' if i['num'] in data.accept else '再练'
                            if i['num'] in data.accept:
                                i.update(fixed=s.today(),parentFixed=True,due=str(parse_day(s.today())+timedelta(days=1)))
                        i.setdefault('confirmedAt',s.now())
                        if 'due' not in i:i['due']=str(parse_day(s.today())+timedelta(days=1))
                        i['variants']=similar_cards(s,c,i,data.lesson)
                out['note']='家长已核对，错答单列复习。'
                state='reviewed'
            else:
                eligible(s,c,data.lesson,data.topic)
                insist(0<=(parse_day(data.day)-parse_day(s.today())).days<=30,'请安排在今天起 30 天内。')
                selected=[v for v in items if v['review']!='略']
                insist(selected,'没有可发布的练习。')
                cfg=out.get('config',{})
                if kind=='generate':
                    coach.validate_origin(s,c,cfg)
                    insist(set(cfg.get('scopeLessons',[]))<=s.training.eligible(c),'课堂进度已调整，请重新选择练习范围。')
                cfg.update(tutorDoc=doc['id'],day=data.day,tutorOrigin='试卷练习' if kind=='paper' else '智能出题' if doc['model'] else '本地组题',
                           topic=data.topic,lesson=data.lesson,amount=len(selected),note='试卷练习' if kind=='paper' else '智能组题',seeded=kind=='generate')
                ids=[]
                faces=set()
                normalized=set()
                for r in selected:
                    if kind=='paper':insist(not r['read'],'有作答痕迹的题目请略过，改用作业批改。')
                    signature=(norm(r['prompt']),norm(r['body']),norm(r['figure']),tuple(sorted(norm(x) for x in r['options'])))
                    insist(signature not in normalized,'题目重复，调换选项顺序也算同一道题。')
                    normalized.add(signature)
                    problem=issues(r) if kind=='paper' else ''
                    insist(not problem,f"第 {r['num']} 题 · {problem}")
                    card=as_card(s,r,cfg,doc)
                    insist(card.lesson in s.training.eligible(c),'题目已超出当前课堂进度。')
                    insist(card.face not in faces,'存在重复题目，请更换其中一题。')
                    faces.add(card.face)
                    ids.append(card.id)
                    if card.id.startswith('spai'):
                        c.execute('INSERT OR IGNORE INTO tutor_cards VALUES(?,?,?)',(card.id,doc['id'],compact(asdict(card))))
                task=uid('tutor',data.day,ids)
                cfg.update(title=cfg['tutorOrigin']+' · '+(coach.scope_title(s,cfg) if kind=='generate' else s.lesson(data.lesson)['title']))
                if kind=='generate':cfg['note']=TOPICS[data.topic][1]+' · '+(cfg.get('lane') or '综合练习')
                c.execute("INSERT OR IGNORE INTO focus_sets VALUES(?,?,?,?,?,?)",
                          (task,data.day,'parent',compact(cfg),compact(ids),s.now()))
                out.update(task=task,day=data.day,note=f'已安排 {len(ids)} 题。')
                state='published'
            doc=change(c,s,doc,state)
        if kind in ('photo','paper'):self.path(doc['id']).unlink(missing_ok=True)
        return shortdoc(doc)


def install(app,study,sessions):
    store=study.store
    service=Tutor(study)
    app.state.tutor=service

    def auth(req,data=None,parent=False,local=False):
        dev=sessions.require(req,parent,local)
        if not parent and req.url.path.startswith('/api/tutor/'):
            from .companion import scene, BLOCKED
            with store.connect() as c:insist(scene(study,c)[0]!='quiz',BLOCKED,423)
        if data:insist(data.epoch==store.epoch,'学习记录已恢复，请刷新。',410)
        return dev['id']

    @app.get('/api/parent/tutor')
    def overview(req:Request):
        auth(req,parent=True)
        service.cleanup()
        with store.connect() as c:
            docs=[shortdoc(getdoc(c,k)) for k, in c.execute("""SELECT id FROM tutor_docs WHERE
               state IN ('waiting','draft','working') OR kind='judge' AND state='ready' OR
               (state='reviewed' AND EXISTS(SELECT 1 FROM json_each(tutor_docs.data,'$.items') v
                WHERE json_extract(v.value,'$.needsReview')=1)) OR
               id IN (SELECT id FROM tutor_docs ORDER BY updated DESC,rowid DESC LIMIT 300)
               ORDER BY updated DESC,rowid DESC""")]
        return dict(**service.router.info(True),check=service.check,docs=docs,epoch=store.epoch)

    @app.post('/api/parent/tutor/control')
    def control(req:Request,data:Control):
        with store.lock:
            dev=auth(req,data,True,True)
            try:service.control(data,dev)
            except Unavailable as e:raise HTTPException(400,str(e)) from None
            return dict(ok=True)

    @app.get('/api/tutor/desk')
    def desk(req:Request):
        dev=auth(req)
        mistakes=[]
        drafts=[]
        variants=[]
        archive=[]
        with store.connect() as c:
            done=study.training.completed(c,study.today())
            tips={}
            for (json_data,) in c.execute("""SELECT data FROM tutor_docs WHERE kind='explain' AND state='ready'
                              AND json_extract(data,'$.source')<>'' ORDER BY updated"""):
                d=json.loads(json_data)
                key=(d['source'],d['num'],d['title'],d['answer'])
                tips.setdefault(key,{})[d['level']]=d['tip']
            for row in rows(c,"""SELECT id,owner,kind,state,data,version FROM tutor_docs
                    WHERE state='reviewed' OR (kind='photo' AND state IN ('waiting','draft','working','failed'))
                    ORDER BY updated DESC"""):
                data=json.loads(row['data'])
                if row['state']=='reviewed':
                    lesson=data.get('lesson','')
                    for it in data['items']:
                        if it['review']!='错':continue
                        key=(row['id'],it['num'],it['prompt'],it['read'])
                        hints=[dict(level=n,tip=t) for n,t in sorted(tips.get(key,{}).items())]
                        last=(it.get('attempts') or [{}])[-1]
                        brief=dict(num=it['num'],lesson=lesson,subject=lesson[:1],caption=study.lessons.get(lesson,{}).get('title',''),
                                   prompt=it['prompt'],topic=data.get('topic',''),kind=row['kind'])
                        if it.get('fixed'):
                            if it['fixed']==study.today() and it.get('variants') and not set(done).intersection(it['variants']):
                                variants.append(dict(id=row['id'],version=row['version'],**brief))
                            archive.append(dict(doc=row['id'],fixed=it['fixed'],response=last.get('text',''),**brief))
                            continue
                        mistakes.append(dict(doc=row['id'],version=row['version'],body=it['body'],options=it.get('options',[]),
                            due=it.get('due',''),read=it['read'],last=last.get('text',''),parent=last.get('parent',''),
                            needsReview=bool(it.get('needsReview')),tips=hints,**brief))
                elif row['kind']=='photo':
                    brief=shortdoc(getdoc(c,row['id']))
                    brief['mine']=row['owner']==dev
                    if brief['mine'] and row['state']=='draft':
                        brief['lines']=[{k:v[k] for k in ('num','prompt','read')} for v in data['items']]
                    drafts.append(brief)
        return dict(**service.router.info(),day=study.today(),pending=drafts,variants=variants,errors=sorted(mistakes,key=lambda r:(r['needsReview'],r['due'])),archive=archive,epoch=store.epoch)

    @app.get('/api/parent/tutor/doc/{key}')
    def detail(req:Request,key:str):
        auth(req,parent=True)
        with store.connect() as c:d=getdoc(c,key)
        d.pop('owner',None)
        if d['state']=='published':
            with store.connect() as c:d['cancelled']=not bool(one(c,'SELECT id FROM focus_sets WHERE id=?',(d['data']['task'],)))
        if d['kind'] in ('judge','photo'):
            with store.connect() as c:
                d['guidance']=[dict(num=v.get('num',''),tip=v.get('tip',''),level=v.get('level'))
                    for (blob,) in c.execute("""SELECT data FROM tutor_docs WHERE state='ready' AND kind='explain'
                        AND (json_extract(data,'$.source')=? OR (?<>'' AND json_extract(data,'$.work')=?)) ORDER BY created LIMIT 150""",
                        (key,d['data'].get('work',''),d['data'].get('work','')))
                    if (v:=json.loads(blob)).get('tip')]
        d['picture']=service.path(key).is_file()
        return d

    @app.get('/api/parent/tutor/image/{key}')
    def picture(req:Request,key:str):
        auth(req,parent=True)
        with store.lock:
            service.cleanup()
            path=service.path(key)
            insist(path.is_file(),'图片已清除。',404)
            return Response(path.read_bytes(),media_type='image/jpeg')

    @app.post('/api/tutor/photo')
    async def photo(req:Request,epoch:str,kind:Literal['photo','paper'],nonce:str,replace:str='',version:int=0):
        auth(req,parent=kind=='paper' or bool(replace))
        insist(12<=len(nonce)<=90 and epoch==store.epoch,'请刷新再上传。',409)
        data=bytearray()
        async for part in req.stream():
            data.extend(part)
            insist(len(data)<=6*1024*1024,'单张图片请小于 6 MB。',413)
        raw=await run_in_threadpool(clean_picture,bytes(data))
        with store.lock:
            dev=auth(req,parent=kind=='paper' or bool(replace))
            insist(epoch==store.epoch,'请刷新再上传。',410)
            key=replace or uid('photo',epoch,nonce)
            with store.connect(write=True) as c:
                if replace:
                    d=getdoc(c,key,version)
                    insist(d['state'] in ('waiting','failed','draft') and d['kind']==kind,'当前图片不能改动。')
                    d['data'].update(items=[],note='图片已替换，请核对后发送。')
                    d=change(c,study,d,'waiting')
                elif one(c,'SELECT id FROM tutor_docs WHERE id=?',(key,)):return shortdoc(getdoc(c,key))
                else:
                    title=('空白试卷' if kind=='paper' else '手写作业')+' · '+study.now()[5:16].replace('T',' ')
                    d=create(c,study,key,kind,'waiting',dev,dict(title=title,items=[]))
                insist(sum(p.stat().st_size for p in service.files.glob('*.jpg'))+len(raw)<=120*1024*1024,'暂存区已满，请家长清理图片。')
                path=service.path(key)
                path.with_suffix('.tmp').write_bytes(raw)
                path.with_suffix('.tmp').replace(path)
            return shortdoc(d)

    @app.post('/api/parent/tutor/audit')
    def audit(req:Request,data:Audit):
        from .tutor_checks import SUBJECTS,check
        with store.lock:
            dev=auth(req,data,True,True)
            key=uid('audit',data.seed)
            with store.connect(write=True) as c:
                if one(c,'SELECT id FROM tutor_docs WHERE id=?',(key,)):return shortdoc(getdoc(c,key))
                title=SUBJECTS[data.subject]+('判题' if data.kind=='judge' else '出题')+'抽查 · 第 '+str(data.group+1)+' 组'
                doc=create(c,study,key,'audit','working',dev,dict(title=title,category=data.kind),FLASH)
            def run(out,send):
                sample=check(data.subject,data.group,data.kind,send)
                count=sum(x['ok'] for x in sample)
                label='符合预期' if data.kind=='judge' else '通过格式检查，仍须人工核题'
                out.update(samples=sample,note=str(count)+' / 10 '+label+'。仅供抽查。')
                return 'ready'
            service.launch(doc,run,dev)
            return shortdoc(doc)

    @app.post('/api/parent/tutor/analyze')
    def analyze(req:Request,data:Analysis):
        with store.lock:
            dev=auth(req,data,True)
            service.cleanup()
            return service.analyze(data,dev)

    @app.get('/api/parent/tutor/prepare')
    def prepare(req:Request,work:str='',lesson:str='',topic:str='',source:str='',index:int=-1):
        auth(req,parent=True)
        with store.connect() as c:
            return coach.prepare(study,c,work=work,lesson=lesson,topic=topic,source=source,index=index)

    @app.post('/api/parent/tutor/preview')
    def preview(req:Request,data:Generate):
        from .tutor_content import cloud_blocked
        auth(req,data,True)
        cfg=data.model_dump(exclude={'epoch'})
        cfg['cloud']=False
        with store.connect() as c:
            seeds,weak=service.selection(c,cfg)
            place=coach.placement(study,c,data.day or study.today())
            return dict(**place,available=min(len(seeds),data.amount),alternatives=max(0,len(seeds)-data.amount),
                         blocked=cloud_blocked(cfg),focus=weak,skills=list(dict.fromkeys(x['tag'] for x in seeds if x['tag']))[:3])

    @app.post('/api/parent/tutor/generate')
    def generate(req:Request,data:Generate):
        with store.lock:
            dev=auth(req,data,True)
            return service.generate(data,dev)

    @app.get('/api/tutor/context/{work}')
    def context(req:Request,work:str):
        auth(req)
        with store.connect() as c:
            w=one(c,'SELECT level,result,tries FROM work WHERE id=?',(work,))
            insist(w,'请重新打开练习。',404)
            return dict(**coach.status(service.router),
                        revision=w['tries']*10+w['level']+int(bool(w['result']))*1000,
                        history=coach.history(c,work,w['level'],w['result']))

    @app.post('/api/tutor/ask')
    def ask(req:Request,data:Help):
        with store.lock:
            dev=auth(req,data)
            insist(service.router.info()['enabled'],'云端辅导已暂停，请使用本地提示。')
            from .companion import allow_coach
            with store.connect() as c:allow_coach(study,c,data.work)
            return service.ask(data,dev)

    @app.get('/api/tutor/result/{key}')
    def result(req:Request,key:str):
        auth(req)
        with store.connect() as c:
            doc=getdoc(c,key)
            d=doc['data']
            insist(doc['kind'] in ('judge','explain'),'请由家长核对。',403)
            if d.get('work') and doc['state']=='ready':
                insist(study.question(c,d['work'])['revision']==d['revision'],'这道题已有新作答，请回到练习。',409)
            if d.get('source'):
                original=getdoc(c,d['source'])
                insist(original['version']==d['originRev'],'原作答已变化，请返回错题本。',409)
            res=shortdoc(doc)
            if doc['state'] in ('ready','reviewed','draft'):
                res.update(coach.visible_feedback(d,doc['state'],doc['kind']))
            return res

    @app.post('/api/parent/tutor/edit')
    def edit(req:Request,data:Edit):
        with store.lock:
            auth(req,data,True)
            return service.save(data,False)

    @app.post('/api/parent/tutor/publish')
    def publish(req:Request,data:Edit):
        with store.lock:
            auth(req,data,True)
            return service.save(data,True)

    @app.post('/api/parent/tutor/discard')
    def discard(req:Request,data:Ref):
        with store.lock:
            auth(req,data,True)
            with store.connect(write=True) as c:
                d=getdoc(c,data.id,data.version)
                insist(d['state'] not in ('published','reviewed'),'已归档。请从任务页撤销安排或更正批改。')
                c.execute('DELETE FROM tutor_docs WHERE id=?',(data.id,))
                service.path(data.id).unlink(missing_ok=True)
            return dict(ok=True)

    @app.post('/api/tutor/withdraw')
    def withdraw(req:Request,data:Ref):
        with store.connect(write=True) as c:
            dev=auth(req,data)
            d=getdoc(c,data.id,data.version)
            insist(d['kind']=='photo' and d['state']=='waiting' and dev==d['owner'],'仅可撤回自己未发送的图片。')
            c.execute('DELETE FROM tutor_docs WHERE id=?',(data.id,))
            service.path(data.id).unlink(missing_ok=True)
            return dict(ok=True)

    @app.post('/api/tutor/verify')
    def verify(req:Request,data:Verify):
        with store.connect(write=True) as c:
            dev=auth(req,data)
            d=getdoc(c,data.id,data.version)
            insist(d['kind']=='photo' and d['state']=='draft' and d['owner']==dev,'请交给家长核对。')
            v=next((x for x in d['data']['items'] if x['num']==data.num),None)
            insist(v and data.read and data.read!=v['read'],'请填写原来写的内容。')
            v.update(read=data.read,review='',decision='待核',flag='孩子更正了实写，请对照原图')
            change(c,study,d,'draft')
            return dict(ok=True)

    @app.post('/api/tutor/variant')
    def variant(req:Request,data:Verify):
        with store.connect(write=True) as c:
            auth(req,data)
            d=getdoc(c,data.id,data.version)
            insist(d['state']=='reviewed','请先由家长核对。')
            v=next((x for x in d['data']['items'] if x['num']==data.num and x.get('fixed')==study.today() and x['review']=='错'),None)
            insist(v and v.get('variants'),'请先订正。')
            allowed=study.training.eligible(c)
            day=study.today()
            key=uid('photo-variant',day,d['id'],v['num'],v['prompt'])
            cards=study.training.bank.cards
            candidate=next((cards[k] for k in v['variants'] if k in cards and cards[k].lesson in allowed),None)
            insist(candidate,'当前进度没有合适的同类题。')
            cfg=dict(topic=candidate.topic,amount=1,title='换一题 · '+candidate.lane)
            c.execute('INSERT OR IGNORE INTO focus_sets VALUES(?,?,?,?,?,?)',(key,day,'free',compact(cfg),compact([candidate.id]),study.now()))
            return dict(task=key)

    @app.post('/api/tutor/check-fix')
    def check_fix(req:Request,data:Verify):
        with store.connect(write=True) as c:
            auth(req,data)
            d=getdoc(c,data.id,data.version)
            insist(d['state']=='reviewed','请先由家长确认。')
            v=next((x for x in d['data']['items'] if x['num']==data.num and x['review']=='错'),None)
            insist(v and v.get('attempts') and not v.get('fixed') and data.read==v['attempts'][-1]['text'],'订正已变化，请重新核对。')
            if not v.get('needsReview'):
                v.update(needsReview=True,requestedAt=study.now())
                change(c,study,d,'reviewed')
            return dict(ok=True)

    @app.post('/api/tutor/fix')
    def fix(req:Request,data:Verify):
        with store.connect(write=True) as c:
            auth(req,data)
            d=getdoc(c,data.id,data.version)
            insist(d['state']=='reviewed','请先由家长确认。')
            v=next((x for x in d['data']['items'] if x['num']==data.num and x['review']=='错'),None)
            insist(v and not v.get('fixed') and data.read,'请写下订正答案。')
            v['needsReview']=False
            v.setdefault('attempts',[]).append(dict(day=study.today(),text=data.read))
            v['attempts']=v['attempts'][-10:]
            match=norm(v['answer'])==norm(data.read)
            if match and d['data'].get('topic')=='vocab':
                match=v['answer'].strip()==data.read.strip()
            if match:
                v['fixed']=study.today()
                v['due']=str(parse_day(study.today())+timedelta(days=1))
            change(c,study,d,'reviewed')
            return dict(ok=match,version=d['version']+1,tip='和家长确认的答案一致。这次记为订正。' if match else '和参考答案不同，请和家长一起看看。')

