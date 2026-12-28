"""Practice-aware tools. Only confirmed study events affect mastery."""
from __future__ import annotations
import base64, json, re, secrets, time, threading
from collections import OrderedDict
from typing import Literal

from fastapi import Request, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from .storage import compact, one, rows, insist
from .router import Unavailable, clean_picture
from .learning import uid
from .coach import clean_text

MEDIA=('handwriting','transcribe','dialogue','speak')
BLOCKED='先交卷核对，再回来查一查。'
CHANGED='这道题已更新，请回到练习。'

def read(c,name):
    r=one(c,'SELECT value FROM meta WHERE name=?',('assist:'+name,))
    return json.loads(r['value']) if r else {}

def write(c,name,obj):
    if obj:c.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('assist:'+name,compact(obj)))
    else:c.execute('DELETE FROM meta WHERE name=?',('assist:'+name,))

def active(s,c):
    ctx=read(c,'live')
    return ctx if ctx.get('day')==s.today() and ctx.get('version')==s.version else {}

def paper(q):
    return bool(q.get('dictation') or q.get('checkText') or
                re.search('默写|听写|拼写|看拼音写|听音写|听词写',q.get('skill','')) or
                q.get('kind')=='open' and re.search('默写|听写|拼写',q.get('prompt','')))

def scene(s,c):
    ctx=active(s,c)
    if ctx.get('quiz'):return 'quiz',''
    lock=read(c,'words')
    if lock.get('until',0)>time.time():return 'paper',''
    work=ctx.get('now')
    if not work:return 'free',''
    r=one(c,'SELECT snapshot,result,level,kind FROM work WHERE id=?',(work,))
    if not r or r['result']:return 'free',''
    if paper(json.loads(r['snapshot'])) and ctx.get('submitted')!=work:return 'paper',work
    if r['kind'] not in ('open','speak') and r['level']<3:return 'practice',work
    return 'free',work

def status(s,c,info):
    mode,work=scene(s,c)
    return dict(**{key:bool(info.get(key)) for key in MEDIA},remaining=info['remaining'],mode=mode,work=work)

def advance(s,c,work):
    ctx=active(s,c)
    if not ctx or ctx.get('quiz') or ctx.get('now')!=work:return
    if not one(c,'SELECT 1 FROM work WHERE id=? AND result IS NOT NULL',(work,)):return
    pending=[k for k in ctx['ids'] if one(c,'SELECT 1 FROM work WHERE id=? AND result IS NULL',(k,))]
    write(c,'live',dict(ctx,now=pending[0],ids=pending,submitted='') if pending else {})

def allow_event(s,c,data):
    ctx=active(s,c)
    insist(not ctx.get('quiz'),BLOCKED,423)
    if data.how=='help':
        r=one(c,'SELECT snapshot FROM work WHERE id=?',(data.work,))
        insist(not r or not paper(json.loads(r['snapshot'])),BLOCKED,423)

def allow_reveal(s,c,work):
    ctx=active(s,c)
    insist(not ctx.get('quiz'),BLOCKED,423)
    row=one(c,'SELECT snapshot,result FROM work WHERE id=?',(work,))
    if row and not row['result'] and paper(json.loads(row['snapshot'])):
        insist(ctx.get('submitted')==work,BLOCKED,423)

def allow_coach(s,c,work):
    mode,_=scene(s,c)
    insist(mode not in ('quiz','paper'),BLOCKED,423)
    if work:allow_reveal(s,c,work)

def quiz_view(s,c,ctx):
    qs=[]
    for w in ctx['ids']:
        q=s.question(c,w)
        insist(not q.get('result') and not q['level'] and not q['tries'],CHANGED,409)
        qs.append(dict(q,quizDraft=ctx['answers'].get(w,'')))
    return dict(plan=ctx['plan'],questions=qs)

def begin(s,c,data):
    ctx=active(s,c)
    if ctx.get('quiz'):
        insist(data.resume or data.quiz,'独立小测还没交卷，请先回到小测。',423)
        return quiz_view(s,c,ctx)
    if data.quiz:
        insist(data.mix and not data.series and not any((data.lesson,data.task,data.mistake,data.original,data.resume,data.training)),
               '请从期末复习选择小测的范围。')
    result=s.study(c,**data.model_dump(exclude={'quiz'}))
    ids=[q['work'] for q in result['questions'] if not q['result']]
    if not ids:return result
    nextctx=dict(day=s.today(),version=s.version,ids=ids,now=ids[0])
    if data.quiz:
        qs=[q for q in result['questions'] if not q['result'] and not q['level'] and not q['tries']
            and q['kind'] in ('choice','number','parts','order')]
        insist(qs,'这组题已经练过，换一组再测吧。')
        plan=dict(result['plan'],quiz=secrets.token_hex(12),items=[q['id'] for q in qs],total=len(qs),done=0)
        nextctx.update(quiz=plan['quiz'],ids=[q['work'] for q in qs],answers={},plan=plan)
        write(c,'live',nextctx)
        return quiz_view(s,c,nextctx)
    if ctx.get('now')==ids[0]:nextctx['submitted']=ctx.get('submitted','')
    write(c,'live',nextctx)
    return result

class Params(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,str_max_length=250)
    epoch:str

class Quiz(Params):
    quiz:str
    work:str=''
    answer:str=Field(default='',max_length=500)
    abandon:bool=False

class Word(Params):
    id:str=Field(min_length=12,max_length=60,pattern=r'^[a-zA-Z0-9-]+$')
    active:bool

class Action(Params):
    work:str=''
    revision:int=Field(default=0,ge=0)
    lang:Literal['zh','en']='zh'

class Upload(Action):
    data:str=Field(min_length=10,max_length=2850000)
    consent:bool
    kind:Literal['math','en','zh']='zh'

class Message(Action):
    text:str=Field(min_length=1,max_length=200)
    conversation:str=Field(pattern='^[a-z0-9-]{12,60}$')
    request:str=Field(pattern='^[a-z0-9-]{12,60}$')
    cloud:bool=False

class ReadAloud(Action):
    ticket:str

class Look(Action):
    query:str=Field(min_length=1,max_length=32)
    confirm:bool=False

def decode(data,limit):
    insist(data.consent,'确认后才能发送。',403)
    try:raw=base64.b64decode(data.data,validate=True)
    except (ValueError,TypeError):raise HTTPException(400,'内容无法读取，请重试。') from None
    insist(0<len(raw)<=limit,'内容太大，请缩短或重写。',413)
    return raw

def lookup(src,term):
    """Return only one matched item. Do not send the full dictionary to an exercise."""
    term=term.strip().lower()
    if term in src['hanzi']:
        v=src['hanzi'][term]
        return dict(title=term,text='、'.join(v['readings'])+'　'+'、'.join(v['examples'][:3]))
    if term in src['words']:
        v=src['words'][term]
        return dict(title=term,text=v['py']+'　'+v.get('note',''),src=v.get('src'))
    for v in src['english']:
        if term in (v['text'].lower(),v['translation'].lower()):
            return dict(title=v['text'],text=v['translation'],src=v['src'])
    m=re.fullmatch(r'([1-9]\d?)([x×*÷/])([1-9])',term.replace(' ',''))
    if m:
        a,op,b=int(m[1]),m[2],int(m[3])
        if op in 'x×*' and a<=9:return dict(title='表内乘法',text=f'{a} × {b} ＝ {a*b}')
        if op in '÷/' and a%b==0 and a//b<=9:return dict(title='乘除关系',text=f'{a} ÷ {b} ＝ {a//b}')
    return None

def local_answer(q,text,turn,level):
    if q.get('dictation') or paper(q):return '先对照自己的原稿，圈出和范字不同的地方，再写一遍。'
    if q['kind']=='speak' and q['lesson'].startswith('e'):
        return 'Try saying the sentence again. What else can you see?' if turn else 'Listen first. Then try one sentence on your own.'
    hints=q.get('hints') or []
    if level>=3:return q.get('why') or '说一说为什么这样做，再检查一遍。'
    if hints:
        if turn and len(hints)>1 and level>=2:return hints[1]
        if turn:return '你发现了什么？先试着说出下一步。'+hints[0]
        return hints[0]
    return '读一遍题目，找出最重要的词。你准备先说哪一点？' if not turn else '把刚才的想法说成完整的一句话，再举一个例子吧。'

def note_use(s,c,work,source):
    # Retain categories only, never the voice, handwriting, transcript or search query.
    if not work:return
    key='activities:'+work
    notes=read(c,key)
    notes[source]={'at':s.now(),'count':notes.get(source,{}).get('count',0)+1}
    write(c,key,notes)


def install(app,study,sessions):
    s=study
    store=s.store
    tutor=app.state.tutor
    router=tutor.router
    # A short, device-bound replay window. Neither audio nor chat enters the study backup.
    conversations=OrderedDict()
    busy=set()
    gate=threading.BoundedSemaphore(3)

    def check(req,data):
        device=sessions.require(req)['id']
        insist(store.epoch==data.epoch,'学习记录已恢复，请刷新。',410)
        return device

    def verify(snap,data):
        insist(snap['revision']==data.revision,CHANGED,409)

    def context(c,data,*,free=False,allow_paper=False):
        mode,current=scene(s,c)
        insist(mode!='quiz' and (mode!='paper' or allow_paper and current==data.work and current),BLOCKED,423)
        if not data.work:
            insist(free and mode=='free','请回到正在做的题目。',423)
            return None,None
        w=one(c,'SELECT * FROM work WHERE id=?',(data.work,))
        insist(w,'请重新进入学习。',404)
        q=s.question(c,data.work)
        verify(q,data)
        raw=json.loads(w['snapshot'])
        if not allow_paper and not w['result']:insist(not paper(raw),BLOCKED,423)
        insist(w['day']==s.today() or w['result'],CHANGED,409)
        return w,raw

    def guard(req,data,cap,generation):
        check(req,data)
        insist(tutor.generation==generation,'设置已更新，请重新确认。',409)
        insist(router.info().get(cap),'请家长在主机开启这项能力。',403)
        with store.connect() as c:context(c,data,free=cap in ('handwriting','transcribe'))

    def call(req,data,cap,fn):
        generation=tutor.generation
        def ready():guard(req,data,cap,generation)
        ready()
        insist(gate.acquire(False),'青团正在忙，请稍等再试。',429)
        try:
            result=fn(ready)
            with store.lock:
                ready()
                if cap!='dialogue' and data.work:
                    with store.connect(write=True) as c:note_use(s,c,data.work,cap)
            return result
        except Unavailable as e:raise HTTPException(503,str(e)) from None
        finally:gate.release()

    @app.get('/api/assist/status')
    def assist_status(req:Request):
        sessions.require(req)
        with store.connect() as c:return status(s,c,router.info())

    @app.get('/api/toolbox')
    def catalog(req:Request):
        from .toolbox import catalog
        sessions.require(req)
        with store.connect() as c:
            mode,_=scene(s,c)
            insist(mode=='free',BLOCKED if mode!='practice' else '正在做题，请回到练习用“随手查”。',423)
            return catalog(store)

    @app.post('/api/assist/words')
    def words(req:Request,data:Word):
        with store.connect(write=True) as c:
            device=check(req,data)
            if data.active:
                insist(not active(s,c).get('quiz'),BLOCKED,423)
                write(c,'words',dict(id=data.id,device=device,until=time.time()+180))
            elif read(c,'words').get('id')==data.id:write(c,'words',{})
        return dict(ok=True)

    @app.post('/api/assist/paper')
    def submit_paper(req:Request,data:Action):
        with store.connect(write=True) as c:
            check(req,data)
            ctx=active(s,c)
            insist(not ctx.get('quiz') and ctx.get('now')==data.work,CHANGED,409)
            w,raw=context(c,data,allow_paper=True)
            insist(paper(raw),'请从听写题核对。')
            ctx['submitted']=data.work
            write(c,'live',ctx)
            return dict(audio=raw.get('audio',[]),why=raw['why'],model=raw.get('model'),clip=raw.get('solutionClip'))

    @app.post('/api/quiz/save')
    def quiz_save(req:Request,data:Quiz):
        with store.connect(write=True) as c:
            check(req,data)
            ctx=active(s,c)
            insist(ctx.get('quiz')==data.quiz and data.work in ctx['ids'],CHANGED,409)
            q=s.question(c,data.work)
            insist(data.answer,'请先完成这道题。')
            ctx['answers'][data.work]=s.normalize_answer(q,data.answer)
            write(c,'live',ctx)
            return dict(saved=True,answers=ctx['answers'])

    @app.post('/api/quiz/submit')
    def quiz_submit(req:Request,data:Quiz):
        with store.connect(write=True) as c:
            check(req,data)
            ctx=active(s,c)
            if ctx.get('quiz')!=data.quiz:
                last=read(c,'lastquiz')
                insist(last.get('quiz')==data.quiz,CHANGED,409)
                return dict(questions=[s.question(c,k) for k in last['ids']],abandoned=last['abandoned'])
            answers=ctx['answers']
            if not data.abandon:
                insist(all(k in answers for k in ctx['ids']),'还有题目没写完。')
                for k in ctx['ids']:
                    r=s.event(c,uid('submit',data.quiz,k),k,0,'try',answers[k],True,exam=True)
                    insist(r['status']=='saved',CHANGED,409)
            ids=[] if data.abandon else ctx['ids']
            write(c,'lastquiz',dict(quiz=data.quiz,ids=ids,abandoned=data.abandon))
            write(c,'live',{})
            return dict(questions=[s.question(c,k) for k in ids],abandoned=data.abandon)

    @app.post('/api/assist/recognize')
    def recognize(req:Request,data:Upload):
        from . import media_ai
        raw=decode(data,2*1024*1024)
        result=call(req,data,'handwriting',lambda g:media_ai.handwriting(router,raw,data.kind,guard=g))
        return dict(text=result)

    @app.post('/api/assist/transcribe')
    def transcribe(req:Request,data:Upload):
        from . import media_ai
        insist(req.url.scheme=='https' or req.state.local,'请通过安全入口录音。',403)
        raw=decode(data,385024)
        result=call(req,data,'transcribe',lambda g:media_ai.transcribe(router,raw,data.lang,guard=g))
        return dict(text=result)

    def use_hint(c,w):
        if w['kind'] in ('number','choice','parts','order') and not w['level'] and not w['result']:
            s.event(c,uid('assist',w['id'],w['tries']),w['id'],w['tries']*10,'help')
        return s.question(c,w['id'])

    @app.post('/api/assist/lookup')
    def query(req:Request,data:Look):
        from .toolbox import catalog
        check(req,data)
        with store.connect(write=True) as c:
            w,raw=context(c,data)
            card=lookup(catalog(store),data.query)
            insist(card,'没有找到。可以查课内字词或表内乘除法。',404)
            obj=w['kind'] not in ('speak','open') and not w['result']
            if obj and not data.confirm:return dict(confirm=True)
            note_use(s,c,w['id'],'lookup')
            if obj:
                # Do not make full-solution lookups count as independent attempts.
                answer=str(raw.get('answer','')).strip().lower()
                if answer and answer in (card['title']+' '+card['text']).lower():
                    return dict(guide=True,question=use_hint(c,w))
            return dict(card=card,question=use_hint(c,w))

    def prune():
        while conversations and (len(conversations)>90 or next(iter(conversations.values()))['time']<time.monotonic()-900):
            conversations.popitem(last=False)

    @app.post('/api/assist/dialogue')
    def chat(req:Request,data:Message):
        device=check(req,data)
        key=(store.epoch,device,data.work,data.conversation)
        text=clean_text(data.text)
        with store.lock:
            with store.connect() as c:
                w,raw=context(c,data)
                level=3 if w['result'] else max(1,w['level'])
            prune()
            prev=conversations.get(key,{})
            if prev.get('request')==data.request:
                insist(prev['turns'][-1]['ask']==text,CHANGED,409)
                return {k:v for k,v in prev['response'].items() if k not in ('audio','speaking')}
            insist(key not in busy,'请等上一句说完。',409)
            busy.add(key)
            history=prev.get('turns',[])
        try:
            if data.cloud:
                from . import media_ai
                answer=call(req,data,'dialogue',lambda g:media_ai.dialogue(router,raw,text,history,level=level,guard=g))
            else:answer=local_answer(raw,text,len(history),level)
            insist(answer,'没有收到讲解，请再试一次。',503)
            with store.connect(write=True) as c:
                check(req,data)
                w,_=context(c,data)
                q=use_hint(c,w)
                note_use(s,c,w['id'],'dialogue' if data.cloud else 'local')
                ticket=secrets.token_hex(16)
                response=dict(reply=answer,question=q,ticket=ticket,cloud=data.cloud)
                conversations[key]=dict(request=data.request,time=time.monotonic(),response=response,
                    turns=(history+[dict(ask=text,reply=answer)])[-3:])
                conversations.move_to_end(key)
                prune()
                return response
        finally:
            with store.lock:busy.discard(key)

    @app.post('/api/assist/speak')
    def speak(req:Request,data:ReadAloud):
        from . import media_ai
        device=check(req,data)
        with store.lock:
            prune()
            match=next((v['response'] for k,v in conversations.items() if k[:3]==(store.epoch,device,data.work)
                        and v['response']['ticket']==data.ticket),None)
            insist(match and match['question']['revision']==data.revision,'请先重新提问。',409)
            guard(req,data,'speak',tutor.generation)
            if match.get('audio'):return dict(audio=match['audio'])
            insist(not match.get('speaking'),'正在准备声音。',409)
            match['speaking']=True
        try:
            audio=call(req,data,'speak',lambda g:media_ai.speak(router,match['reply'],data.lang,guard=g))
            encoded=base64.b64encode(audio).decode('ascii')
            with store.lock:match['audio']=encoded
            return dict(audio=encoded)
        finally:
            with store.lock:match.pop('speaking',None)

    install_review(app,store,sessions,check,context)


def install_review(app,store,sessions,check,context):
    # Keep only drawings the child explicitly sent home. Excluded from study exports.
    def expire(c):
        c.execute('DELETE FROM ink_reviews WHERE saved<? OR epoch<>?',(time.time()-7*86400,store.epoch))
    with store.connect(True,True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS ink_reviews(
            work TEXT PRIMARY KEY, epoch TEXT NOT NULL, saved REAL NOT NULL, image BLOB NOT NULL)""")
        expire(c)

    def purge():
        with store.connect(True,True) as c:expire(c)
    app.state.cleanup_ink=purge

    @app.post('/api/assist/keep')
    def keep(req:Request,data:Upload):
        check(req,data)
        raw=clean_picture(decode(data,2*1024*1024))
        insist(len(raw)<=1024*1024,'笔迹太大，请重新写。')
        with store.lock:
            with store.connect() as c:
                w,q=context(c,data,allow_paper=True)
                insist(w['kind']=='open' or paper(q),'这道题可以直接输入答案。')
            with store.connect(True,True) as c:
                expire(c)
                insist(c.execute('SELECT COUNT(*) FROM ink_reviews WHERE work<>?',(data.work,)).fetchone()[0]<50,
                       '请家长先核对已保存的笔迹。')
                c.execute('INSERT OR REPLACE INTO ink_reviews VALUES(?,?,?,?)',(data.work,store.epoch,time.time(),raw))
        return dict(ok=True)

    @app.get('/api/parent/ink')
    def review(req:Request):
        sessions.require(req,True)
        with store.lock:
            with store.connect(True,True) as a:
                expire(a)
                items=rows(a,'SELECT work,saved FROM ink_reviews ORDER BY saved DESC')
            with store.connect() as c:
                for i in items:
                    r=one(c,'SELECT day,caption,snapshot FROM work WHERE id=?',(i['work'],))
                    if r:
                        q=json.loads(r['snapshot'])
                        i.update(day=r['day'],lesson=r['caption'],prompt=q['prompt'],why=q['why'])
        return [i for i in items if 'prompt' in i]

    @app.get('/api/parent/ink/{work}')
    def paper_image(req:Request,work:str):
        sessions.require(req,True)
        with store.connect(True,True) as c:
            expire(c)
            r=one(c,'SELECT image FROM ink_reviews WHERE work=?',(work,))
            insist(r,'笔迹已核对或过期。',404)
            return dict(image=base64.b64encode(r['image']).decode('ascii'))

    @app.post('/api/parent/ink/clear')
    def remove(req:Request,data:Action):
        sessions.require(req,True)
        with store.connect(True,True) as c:
            check(req,data)
            c.execute('DELETE FROM ink_reviews WHERE work=?',(data.work,))
        return dict(ok=True)

