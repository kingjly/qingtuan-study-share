"""The local HTTP boundary. Use a non-proxied listener and a single origin."""
from __future__ import annotations
from contextlib import asynccontextmanager
import json,secrets
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,Request,Response,HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,ConfigDict
from .storage import Storage,BASE,rows,one,insist,at_home,default_dir,setting
from .access import Access,is_local
from .learning import Learning,parse_day
from . import words, secure_voice, companion

class OfflineFiles(StaticFiles):
    """Serve consistent MIME types even when Windows file associations vary."""
    formats = {
        '.html': 'text/html; charset=utf-8',
        '.js': 'text/javascript; charset=utf-8',
        '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml',
        '.json': 'application/json',
        '.mp3': 'audio/mpeg',
        '.pdf': 'application/pdf',
    }

    def file_response(self, full_path, stat_result, scope, status_code=200):
        response = super().file_response(full_path, stat_result, scope, status_code)
        mime = self.formats.get(Path(full_path).suffix.lower())
        if mime and isinstance(response, FileResponse):
            response.media_type = mime
            response.headers['Content-Type'] = mime
        return response


class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",str_max_length=250)
class Login(Strict):
    pin:str=Field(max_length=80)
    old:str=Field(default="",max_length=80)
    action:Literal["setup","unlock","change"]="unlock"
class Permission(Strict):
    id:str
    allow:bool
    label:str=Field(default="",max_length=20)
class Drill(Strict):
    topic:str
    lane:str=''
    book:Literal['','ca','cb','ma','mb','ea','eb']=''
    unit:str=''
    mode:Literal['base','deep','mix']='mix'
    tables:list[int]=Field(default_factory=list,max_length=9)
    amount:int=Field(default=5,ge=1,le=15)
    search:str=Field(default='',max_length=50)
    seed:str=''
    ahead:bool=False
class ParentDrill(Drill):
    day:str
    pins:list[str]=Field(default_factory=list,max_length=15)
    skip:list[str]=Field(default_factory=list,max_length=100)
    repeat:bool=False
    note:str=Field(default='',max_length=32)
class SpotCheck(Strict):
    work:str
    verdict:Literal["pass","again"]
    mistake:str=Field(default='',max_length=1)
    epoch:str
class DailyLimit(Strict):
    amount:int=Field(ge=0,le=60)
class Start(Strict):
    quiz:bool=False
    training:Drill|None=None
    lesson:str=""
    stage:str="review"
    task:str=""
    mistake:str=""
    original:str=""
    resume:bool=False
    mix:str=""
    scope:str="book"
    mode:Literal["mix","base","deep"]="mix"
    limit:Literal[5,10,15]=5
    series:str=""
class WordMark(Strict):
    book:Literal["ca","cb"]
    key:str
    value:Literal[0,1,2]
    epoch:str
class Sheet(Strict):
    book:Literal["ca","cb"]
    words:list[str]=Field(max_length=50)
    previous:list[str]=Field(max_length=50)
    epoch:str
class Event(Strict):
    id:str=Field(pattern=r"^[a-zA-Z0-9-]{12,80}$")
    work:str
    revision:int=Field(ge=0)
    how:Literal["try","help","finish"]
    answer:str=Field(default="",max_length=500)
    solo:bool=False
    epoch:str=""
class Progress(Strict):
    subject:Literal['c','m','e']
    lesson:str
class Assignment(Strict):
    day:str
    lesson:str=""
    stage:str="review"
    amount:int=Field(default=1,ge=1,le=50)
    indices:list[int]|None=Field(default=None,max_length=50)
    repeat:bool=False
    similar:str=""
    note:str=Field(default="",max_length=32)
class Inspection(Strict):
    work:str
    verdict:Literal['pass','again']
class Confirmation(Strict):
    book:str
    status:Literal['match','different','unknown']
    # None only updates the book. An explicit empty string clears this subject.
    lesson:str|None=None
class Network(Strict):
    address:str=""
    remember:bool=False

class LocalOnly:
    port=8765
    address=''
    def allows(self,server,client):return False
    def status(self):return dict(address='',choices=[],port=self.port,canStop=False,error='开发模式仅供本机使用。')

def create_app(root=None,*,network=None,clock=at_home,asset_dir=BASE):
    base=Path(asset_dir)
    pack=json.loads((base/"content/courses.json").read_text(encoding="utf-8"))
    store=Storage(root or default_dir(),pack,clock)
    sessions=Access(store)
    study=Learning(store)
    net=network or LocalOnly()
    import asyncio
    from contextlib import asynccontextmanager
    @asynccontextmanager
    async def lifespan(application):
        async def prune():
            while True:
                await asyncio.sleep(300)
                try:
                    await asyncio.to_thread(application.state.tutor.cleanup)
                    await asyncio.to_thread(application.state.cleanup_ink)
                except OSError:pass
        task=asyncio.create_task(prune())
        try:yield
        finally:
            task.cancel()
            application.state.tutor.pool.shutdown(wait=False,cancel_futures=True)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.state.study=study
    app.state.store=store
    app.state.net=net
    app.state.instance=secrets.token_hex(12)

    @app.middleware("http")
    async def boundary(req:Request,call_next):
        host=req.headers.get("host","").lower()
        address=host.partition(':')[0]
        client=req.client.host if req.client else ""
        local=address in ("localhost","127.0.0.1") and client in ("127.0.0.1","::1")
        secure=req.scope.get('scheme')=='https'
        if secure:
            if not secure_voice.valid_endpoint(req,net,host):
                return JSONResponse({'detail':'请使用主机显示的安全地址。'},status_code=403)
            local=False
        elif hasattr(net,'local_url'):
            # Do not derive local privileges from a Host header supplied at a LAN socket.
            endpoint=req.scope.get('server')
            if not endpoint or host not in (f'{endpoint[0]}:{net.port}', 'localhost:'+str(net.port) if endpoint[0]=='127.0.0.1' else None):
                return JSONResponse({"detail":"请核对主机上的访问地址。"},status_code=403)
            local=local and endpoint[0]=='127.0.0.1'
        if not local and not await asyncio.to_thread(net.allows,address,client):
            return JSONResponse({"detail":"请使用主机显示的家庭地址。"},status_code=403)
        req.state.local=local
        if req.url.path.startswith("/api/"):
            origin=req.headers.get("origin")
            if (origin and origin!=("https://" if secure else "http://")+host) or req.headers.get('sec-fetch-site')=="cross-site":
                return JSONResponse({"detail":"请从学习页面操作。"},status_code=403)
            if req.method!="GET" and req.headers.get("x-qingtuan")!="home":
                return JSONResponse({"detail":"请重新打开学习页面。"},status_code=403)
            size=req.headers.get("content-length","0")
            limit={'/api/assist/recognize':3*1024*1024,'/api/assist/transcribe':535000,
                   '/api/assist/keep':3100000,'/api/quiz/submit':34000,'/api/parent/restore':80*1024*1024,'/api/tutor/photo':6*1024*1024,
                   '/api/parent/tutor/edit':160000,'/api/parent/tutor/publish':160000}.get(req.url.path,10000)
            if not size.isdecimal() or len(size)>10 or int(size)>limit:
                return JSONResponse({"detail":"提交内容太大，请检查文件。"},status_code=413)
        res=await call_next(req)
        res.headers["X-Content-Type-Options"]="nosniff"
        res.headers["Referrer-Policy"]="no-referrer"
        res.headers["X-Frame-Options"]="DENY"
        res.headers["Permissions-Policy"]= ("microphone=(self)" if secure or local else "microphone=()") + ", camera=(), geolocation=()"
        res.headers["Content-Security-Policy"]="default-src 'self'; img-src 'self' data: blob:; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; media-src 'self' blob: data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        if req.url.path.startswith('/api/') or req.url.path in ('/','/index.html'):
            res.headers['Cache-Control']='no-store'
        return res

    @app.exception_handler(RequestValidationError)
    async def bad_input(req,exc):
        return JSONResponse({"detail":"信息不完整，请核对后再试。"},status_code=422)
    @app.get("/api/ping")
    def ping(req:Request):
        info=dict(service="qingtuan-study",appVersion="1.5.1",version=study.version,instance=app.state.instance)
        if is_local(req):
            with store.connect(True) as c:info['needsSetup']=not bool(setting(c,'secret'))
        return info
    @app.get("/api/gate")
    def gate(req:Request,res:Response):
        info=sessions.gate(req,res)
        if info["state"]=="ok":info.update(epoch=store.epoch,version=study.version)
        if is_local(req) and hasattr(net,"preferred"):info.update(port=net.port,preferred=net.preferred)
        return info
    @app.post("/api/unlock")
    def unlock(req:Request,res:Response,data:Login):
        return sessions.unlock(req,res,**data.model_dump())
    @app.post("/api/lock")
    def lock(req:Request,res:Response):
        return sessions.logout(req,res)
    @app.post("/api/forget")
    def forget(req:Request,res:Response):
        return sessions.logout(req,res,True)
    @app.get("/api/catalog")
    def catalog(req:Request):
        sessions.require(req)
        return study.catalog()
    @app.get("/api/home")
    def home(req:Request):
        sessions.require(req)
        with store.connect(write=True) as c:
            h=study.home(c)
            h['epoch']=store.epoch
            info=app.state.tutor.router.info()
            h['assist']=companion.status(study,c,info)
            h['tutor']=info['enabled'] and info['text']
            h['tutorCount']=sum(1 for (data,) in c.execute("SELECT data FROM tutor_docs WHERE state='reviewed'") for row in json.loads(data).get('items',[]) if row.get('review')=='错' and not row.get('fixed'))
            return h
    @app.get("/api/literacy/{book}")
    def wordlist(req:Request,book:str):
        sessions.require(req)
        with store.connect() as c:insist(companion.scene(study,c)[0]!='quiz',companion.BLOCKED,423)
        with store.connect() as c:return words.state(study,c,book)
    @app.post("/api/literacy")
    def selfcheck(req:Request,data:WordMark):
        sessions.require(req)
        with store.connect(write=True) as c:return words.mark(study,c,**data.model_dump())
    @app.post("/api/parent/literacy")
    def teacher(req:Request,data:Sheet):
        sessions.require(req,True)
        with store.connect(write=True) as c:return words.sheet(study,c,**data.model_dump())
    @app.get("/api/training")
    def child_targets(req:Request):
        sessions.require(req)
        with store.connect() as c:return study.training.overview(c)
    @app.post("/api/training/preview")
    def drill_preview(req:Request,data:Drill):
        sessions.require(req)
        with store.connect() as c:return study.training.preview(c,data.model_dump())
    @app.get("/api/training/reveal/{work}")
    def drill_solution(req:Request,work:str):
        sessions.require(req)
        with store.connect() as c:
            companion.allow_reveal(study,c,work)
            row=one(c,"SELECT snapshot FROM work WHERE id=?",(work,))
            insist(row,"请重新打开这道练习。",404)
            q=json.loads(row['snapshot'])
            insist(q.get('selfRate') or q['kind']=='open',"这道题请先独立作答。")
            clip=q.get('solutionClip')
            sample=q.get('samples',{}).get(q.get('model'))
            if not clip and sample:clip=dict(src=sample,lang='en' if q['lesson'][0]=='e' else 'zh',text=q['model'])
            return dict(why=q['why'],clip=clip,model=q.get('model'))
    @app.post("/api/parent/training/preview")
    def parent_preview(req:Request,data:ParentDrill,offset:int=0):
        sessions.require(req,True)
        with store.connect() as c:return study.training.preview(c,data.model_dump(),True,max(0,offset))
    @app.post("/api/parent/training")
    def parent_assign(req:Request,data:ParentDrill):
        sessions.require(req,True)
        with store.connect(write=True) as c:return study.training.assign(c,data.model_dump())
    @app.get("/api/parent/training")
    def parent_report(req:Request):
        sessions.require(req,True)
        with store.connect() as c:return study.training.report(c)
    @app.post("/api/parent/training/check")
    def parent_check(req:Request,data:SpotCheck):
        sessions.require(req,True)
        with store.connect(write=True) as c:
            insist(data.epoch==store.epoch,"学习记录有更新，请刷新后重新检查。",410)
            return study.training.inspect(c,data.work,data.verdict,data.mistake)
    @app.post("/api/parent/training/limit")
    def parent_limit(req:Request,data:DailyLimit):
        sessions.require(req,True)
        with store.connect(write=True) as c:
            c.execute("INSERT OR REPLACE INTO meta VALUES('focus:limit',?)",(str(data.amount),))
        return dict(ok=True)
    @app.get("/api/mistakes")
    def mistakes(req:Request):
        sessions.require(req)
        with store.connect() as c:insist(companion.scene(study,c)[0]!='quiz',companion.BLOCKED,423)
        with store.connect() as c:return study.mistakes(c)
    @app.post("/api/study")
    def activity(req:Request,data:Start):
        sessions.require(req)
        with store.connect(write=True) as c:
            result=companion.begin(study,c,data)
            return dict(**result,epoch=store.epoch,version=study.version)
    @app.post("/api/event")
    def event(req:Request,data:Event):
        sessions.require(req)
        with store.connect(write=True) as c:
            insist(not data.epoch or data.epoch==store.epoch,"家庭记录已经恢复，请重新进入练习。未写入旧页面的答案。",410)
            companion.allow_event(study,c,data)
            response=study.event(c,**data.model_dump(exclude={'epoch'}))
            companion.advance(study,c,data.work)
            return response
    @app.get("/api/parent/overview")
    def overview(req:Request):
        sessions.require(req,True)
        with store.connect() as c:
            return dict(day=study.today(),positions=study.positions(c),books=rows(c,"SELECT * FROM books"),
                        local=is_local(req),version=study.version)
    @app.post("/api/parent/position")
    def position(req:Request,data:Progress):
        sessions.require(req,True)
        with store.connect(write=True) as c:return study.set_position(c,data.subject,data.lesson)
    @app.post("/api/parent/book")
    def book(req:Request,data:Confirmation):
        sessions.require(req,True)
        b=pack['books'].get(data.book)
        insist(b,"教材不存在。")
        with store.connect(write=True) as c:
            old=one(c,"SELECT status,edition FROM books WHERE book=?",(data.book,))
            c.execute("INSERT OR REPLACE INTO books VALUES(?,?,?,?)",(data.book,b['version'],data.status,study.now()))
            if not old or old['status']!=data.status or old['edition']!=b['version']:
                study.replan(c,b['subject'])
            if data.status=='different':
                pos=study.positions(c).get(b["subject"])
                if pos and pos['lesson'].startswith(data.book):study.set_position(c,b['subject'],'')
            elif data.lesson is not None:
                if data.lesson:
                    insist(study.lesson(data.lesson)['book']==data.book,"请在所选教材中选择本课。")
                study.set_position(c,b['subject'],data.lesson)
            return dict(ok=True)
    @app.get("/api/parent/lesson/{key}")
    def outline(req:Request,key:str,stage:str):
        sessions.require(req,True)
        options=study.lesson(key)['stages'].get(stage,[])
        return [dict(kind=v['kind'],skill=v['skill'],prompt=v['prompt'],challenge=v.get('challenge',False),track=v.get('track'),body=v.get('body',''),fields=v.get('fields',[])) for v in (study.items[i] for i in options)]
    @app.get("/api/parent/tasks")
    def tasks(req:Request,day:str):
        sessions.require(req,True)
        parse_day(day)
        with store.connect() as c:
            normal=study.display_plans(c,study.scheduled(c,day,True),False)
            return normal+study.training.progress(c,study.training.parents(c,day))
    @app.post("/api/parent/tasks")
    def assign(req:Request,data:Assignment):
        sessions.require(req,True)
        with store.connect(write=True) as c:return study.assign(c,**data.model_dump())
    @app.delete("/api/parent/tasks/{key}")
    def cancel(req:Request,key:str):
        sessions.require(req,True)
        with store.connect(write=True) as c:
            c.execute("DELETE FROM tasks WHERE id=? AND source='parent' AND day>=?",(key,study.today()))
            c.execute("DELETE FROM focus_sets WHERE id=? AND source='parent' AND day>=?",(key,study.today()))
        return dict(ok=True)
    @app.get("/api/parent/devices")
    def get_devices(req:Request):
        sessions.require(req,True,True)
        return sessions.devices()
    @app.post("/api/parent/devices")
    def confirm_device(req:Request,data:Permission):
        sessions.require(req,True,True)
        return sessions.permit(data.id,data.allow,data.label)
    @app.get("/api/parent/network")
    def network_status(req:Request):
        sessions.require(req,True,True)
        return net.status()
    @app.post("/api/parent/network")
    def network_change(req:Request,data:Network):
        sessions.require(req,True,True)
        insist(hasattr(net,'change'),"请用家庭启动程序启动服务。")
        return net.change(data.address,data.remember)
    @app.post("/api/parent/stop")
    def stop(req:Request):
        sessions.require(req,True,True)
        insist(hasattr(net,'stop'),"请在电脑上退出服务。")
        net.stop()
        return dict(ok=True)
    @app.get("/api/parent/backup")
    def backup(req:Request):
        sessions.require(req,True,True)
        return Response(content=store.download(),media_type="application/octet-stream",
           headers={"Content-Disposition":f'attachment; filename="Qingtuan-{study.today()}.sqlite3"'})
    @app.post("/api/parent/restore")
    async def restore(req:Request):
        sessions.require(req,True,True)
        insist(req.headers.get("x-confirm")=="restore","请确认要恢复这份备份。")
        from starlette.concurrency import run_in_threadpool
        raw=bytearray()
        async for block in req.stream():
            raw.extend(block)
            insist(len(raw)<=80*1024*1024,"备份过大，请检查文件。",413)
        name=await run_in_threadpool(store.restore,bytes(raw))
        app.state.tutor.restored()
        app.state.cleanup_ink()
        return dict(backup=name)
    @app.get("/api/parent/report")
    def report(req:Request,day:str,week:bool=False):
        sessions.require(req,True)
        from .reports import summary
        with store.connect() as c:return summary(c,study,day,week)
    @app.get("/api/parent/record/{key}")
    def record(req:Request,key:str):
        sessions.require(req,True)
        from .reports import detail
        with store.connect() as c:return detail(c,study,key)
    @app.post("/api/parent/check")
    def inspect(req:Request,data:Inspection):
        sessions.require(req,True)
        with store.connect(write=True) as c:
            insist(one(c,"SELECT 1 FROM work WHERE id=? AND result='speak'",(data.work,)),"孩子完成跟读后才能抽查。")
            now=study.now()
            c.execute("INSERT OR REPLACE INTO checks VALUES(?,?,?)",(data.work,data.verdict,now))
            c.execute("INSERT OR REPLACE INTO check_history VALUES(?,?,?,?)",(data.work,now[:10],data.verdict,now))
        return dict(ok=True)

    secure_voice.install(app,sessions,net)
    from .tutor import install
    install(app,study,sessions)
    companion.install(app,study,sessions)
    app.mount("/media",OfflineFiles(directory=base/"media"),name="media")
    dist=base/"client"/"dist"
    if dist.exists():
        app.mount("/",OfflineFiles(directory=dist,html=True),name="pages")
    return app

