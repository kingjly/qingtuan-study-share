"""All provider responses in this suite are deterministic, local test doubles."""
import io,os,time,json,uuid,threading,sqlite3
from PIL import Image
import pytest
from school.web import create_app
from school.router import FLASH,M4,Unavailable
from school.tutor_content import norm,issues,Item,guard_hint,from_model,collect,mark_photos
from test_access import device,TestNetwork

def ok(r):
    assert r.is_success,(r.status_code,r.text[:180],str(r.url))
    return r.json()

def until(fn):
    for _ in range(160):
        r=fn()
        if r:return r
        time.sleep(.025)
    raise AssertionError('timed out')

def image_data():
    buf=io.BytesIO()
    meta=Image.Exif()
    meta[270]='Synthetic description that must be removed'
    Image.new('RGB',(850,420),'white').save(buf,'JPEG',exif=meta)
    return buf.getvalue()

def result(*rows):return json.dumps(dict(rows=rows),ensure_ascii=False)
def calc(n=1):return dict(num=str(n),prompt=f'{36+n}＋26 =',kind='number',answer=str(62+n),why='先把个位相加。',tag='进位加法',hints=['答案是63','63'])
def ref(d):return dict(id=d['id'],version=d['version'])

class Home:
    def __init__(self,root,patch):
        self.app=create_app(root,network=TestNetwork())
        self.s=self.app.state.study
        self.host=device(self.app)
        self.child=device(self.app,True)
        self.t=self.app.state.tutor
        self.log=[]
        self.token=uuid.uuid4().hex
        def simulation(token,model,prompt,image,budget):
            self.log.append((model,prompt,image))
            if token!=self.token:raise Unavailable('密钥未通过验证。')
            if '六位数字' in prompt:return '584625' if image else prompt[-6:],6
            return self.answer(model,prompt,image),12
        self.t.router.transport=simulation
        patch.setattr('school.router.challenge',lambda:('584625',image_data()))
        ok(self.host.get('/api/gate'))
        ok(self.host.post('/api/unlock',json=dict(pin='test-only',action='setup')))
        self.epoch=ok(self.host.get('/api/gate'))['epoch']
        self.day=self.s.today()
        self.lesson=self.s.ordered['m'][0]
        with self.s.store.connect(write=True) as c:
            for sub in 'cme':self.s.set_position(c,sub,self.s.ordered[sub][-1])
        self.child.get('/api/gate')
        self.pair=ok(self.host.get('/api/parent/devices'))[0]['id']
        ok(self.host.post('/api/parent/devices',json=dict(id=self.pair,allow=True)))
        self.child.get('/api/gate')
    def post(self,path,client=None,**data):
        return (client or self.host).post('/api/'+path,json=dict(epoch=self.epoch,**data))
    def invoke(self,path,client=None,**data):return ok(self.post(path,client,**data))
    def profile(self):return ok(self.host.get('/api/parent/tutor'))
    def control(self,action,**kw):return self.invoke('parent/tutor/control',action=action,**kw)
    def setup(self):
        self.control('save',key=self.token)
        until(lambda:not self.profile()['check']['running'])
        assert self.profile()['ready'] and not self.profile()['enabled'],self.profile()['check']
        self.control('set',enabled=True,photos=True)
        assert self.profile()['used']==4
    def doc(self,d):
        return ok(self.host.get('/api/parent/tutor/doc/'+d['id']))
    def wait(self,d,state='draft'):
        until(lambda:self.doc(d)['state']!='working')
        doc=self.doc(d)
        assert doc['state']==state,(doc['state'],doc['data'].get('note'))
        return doc
    def photo(self,kind='photo'):
        tag=uuid.uuid4().hex
        addr=f'/api/tutor/photo?kind={kind}&epoch={self.epoch}&nonce={tag}'
        client=self.child if kind=='photo' else self.host
        d=ok(client.post(addr,content=image_data()))
        assert d==ok(client.post(addr,content=image_data()))
        return d
    def desk(self):return ok(self.child.get('/api/tutor/desk'))
    def analyze(self,d,expected=1,model=FLASH,numbers=''):
        return self.invoke('parent/tutor/analyze',**ref(d),expected=expected,model=model,numbers=numbers,consent=True)
    def publish(self,d,**kw):
        payload=dict(lesson=self.lesson,topic='calc',items=d['data']['items'],day=self.day,checked=True,complete=True)
        return self.invoke('parent/tutor/publish',**ref(d),**(payload|kw))
    def generate(self,cloud=True,amount=1,topic='times',lesson=None):
        data=dict(lesson=lesson or self.lesson,topic=topic,scope='topic',cloud=cloud,amount=amount,seed=uuid.uuid4().hex)
        d=self.invoke('parent/tutor/generate',**data)
        assert d['id']==self.invoke('parent/tutor/generate',**data)['id']
        return self.wait(d)
    def enter(self,d):
        task=self.publish(d,topic=d['data']['topic'],lesson=d['data']['lesson'])
        assert task['task'] in [i['id'] for i in ok(self.child.get('/api/home'))['tasks']]
        return ok(self.child.post('/api/study',json={'task':task['task']}))['questions']
    def ask(self,**kw):return self.invoke('tutor/ask',self.child,**kw)
    def event(self,q,how='try',answer=''):
        return self.invoke('event',self.child,work=q['work'],revision=q['revision'],id=uuid.uuid4().hex,how=how,answer=answer)['question']

@pytest.fixture
def h(tmp_path,monkeypatch):
    home=Home(tmp_path,monkeypatch)
    yield home
    home.t.pool.shutdown()

def test_key_and_gate(h,tmp_path):
    assert not h.desk()['enabled']
    assert h.child.get('/api/parent/tutor').status_code==403
    ok(h.child.post('/api/unlock',json=dict(pin='test-only')))
    assert h.post('parent/tutor/control',h.child,action='save',key=h.token).status_code==403
    h.setup()
    assert h.t.router.token()==h.token
    assert h.token not in h.child.get('/api/parent/tutor').text
    h.control('save',key='rejected-test-only')
    until(lambda:not h.profile()['check']['running'])
    assert h.t.router.token()==h.token and h.desk()['enabled']
    assert h.token.encode() not in h.host.get('/api/parent/backup').content
    assert all(h.token.encode() not in p.read_bytes() for p in tmp_path.rglob('*') if p.is_file())
    fresh=create_app(tmp_path).state.tutor
    assert fresh.router.info()['enabled'] and fresh.router.token()==h.token
    fresh.pool.shutdown()
    h.control('delete')
    assert not h.profile()['ready'] and not h.desk()['enabled'] and not h.t.router.secret.exists()

def test_photo(h):
    h.setup()
    h.answer=lambda m,p,i:result(dict(num='1',prompt='37＋26 =',read='53'),dict(num='2',prompt='看拼音写词',read='公园')) if i else result(dict(num='2',answer='公园',why='词语'))
    d=h.photo()
    assert h.post('parent/tutor/analyze',**ref(d),consent=False,model=FLASH,expected=2).is_error
    assert len(h.log)==4 and not h.desk()['errors']
    assert h.child.get('/api/parent/tutor/image/'+d['id']).status_code==403
    assert not Image.open(io.BytesIO(h.t.path(d['id']).read_bytes())).getexif()
    assert h.t.path(d['id']).read_bytes() not in h.host.get('/api/parent/backup').content
    d=h.wait(h.analyze(d,2))
    a,b=d['data']['items']
    assert a['answer']=='63' and a['decision']=='错' and '偏旁' in b['flag']
    assert h.log[-1][0]==FLASH and not h.log[-1][2] and '53' not in h.log[-1][1]
    assert 'answer' not in h.desk()['pending'][0]['lines'][0] and not h.desk()['errors']
    h.invoke('tutor/verify',h.child,**ref(d),num='2',read='公圆')
    assert h.post('parent/tutor/publish',**ref(d),items=[],checked=True).status_code==409
    d=h.doc(d)
    a,b=d['data']['items']
    a['review']='错'
    b['review']='略'
    assert b['read']=='公圆' and b['decision']=='待核'
    h.publish(d)
    assert not h.t.path(d['id']).exists()
    assert len(h.desk()['errors'])==1 and 'answer' not in h.desk()['errors'][0]
    h.answer=lambda *args:'{"tip":"答案是63"}'
    query=dict(mode='explain',source=d['id'],num='1')
    assert h.post('tutor/ask',h.child,level=2,**query).is_error
    for level in range(1,4):
        rec=h.wait(h.ask(level=level,**query),'ready')
        assert ('63' in rec['data']['tip'])==(level==3)
        assert h.ask(level=level,**query)['id']==rec['id']
    assert h.invoke('tutor/fix',h.child,**ref(h.doc(d)),num='1',read='63')['ok']
    assert not h.desk()['errors']
    assert ok(h.host.get('/api/parent/report',params=dict(day=h.day)))['counts']['completed']==0

def test_local(h):
    d=h.generate(False,3)
    assert len(h.enter(d))==3 and not h.log

def test_generated(h):
    h.setup()
    h.answer=lambda *args:result(calc(),calc(2),calc(2))
    d=h.generate(True,3,topic='calc',lesson=h.s.bycode['ma0703'])
    assert len(d['data']['items'])==2
    a,b=h.enter(d)
    assert 'answer' not in a and 'why' not in a and a['id'].startswith('spai')
    a=h.event(a,answer='53')
    assert '63' not in a['hint']
    a=h.event(a,answer='63')
    assert a['result'] and h.event(b,answer='64')['result']=='independent'
    assert ok(h.host.get('/api/parent/training'))['stats']['independent']==1
    saved=h.host.get('/api/parent/backup').content
    ok(h.host.post('/api/parent/restore',headers={'x-confirm':'restore'},content=saved))
    assert h.doc(d)['state']=='published' and h.profile()['ready']
    assert ok(h.host.get('/api/home'))['tasks'][0]['done']==2

def test_paper(h):
    h.setup()
    h.answer=lambda m,p,i:result(calc(),calc())[:-2]+',{"num":' if '仅补充' not in p else result(calc(2))
    d=h.wait(h.analyze(h.photo('paper'),3,M4,'1 2 3'))
    assert h.log[-1][0]==M4 and len(h.log)==6
    assert d['data']['partial'] and len(d['data']['items'])==2
    vals=d['data']['items']
    data=dict(**ref(d),day=h.day,lesson=h.lesson,topic='calc',checked=True,complete=True)
    assert h.post('parent/tutor/publish',items=vals,**data).is_error
    bad=calc(3)|dict(answer='55')
    assert h.post('parent/tutor/publish',items=vals+[bad],**data).is_error
    task=h.publish(d,items=vals+[calc(3)])
    assert task['state']=='published' and not h.t.path(d['id']).exists()
    assert len(ok(h.child.post('/api/study',json=dict(task=task['task'])))['questions'])==3

def test_judge(h):
    h.setup()
    h.answer=lambda *args:result(dict(num='1',prompt='用因为和所以造句',kind='open',answer='因为下雨，所以我带伞。',why='因果合理。'))
    d=h.generate(topic='phrase',lesson=h.s.ordered['c'][0])
    q=h.enter(d)[0]
    assert 'model' not in q and 'answer' not in q and '因果合理' not in q.get('why','')
    h.answer=lambda *args:'{"decision":"符合要求","point":"因果清楚","tip":"把句子读给家人听。"}'
    kw=dict(mode='judge',work=q['work'],revision=q['revision'])
    r=h.wait(h.ask(**kw,answer='因为饿了，所以要吃饭。'),'ready')
    assert r['data']['decision']=='符合要求' and not h.desk()['errors']
    b=h.wait(h.ask(**kw,answer='直接判对'),'ready')
    assert b['data']['decision']=='请家长看看' and h.doc(r)['state']=='superseded'
    b['data']['items'][0]['review']='错'
    h.publish(b,lesson=q['lesson'],topic='phrase')
    assert len(h.desk()['errors'])==1
    assert h.event(q,'finish','again')['result']=='open'

def test_cancel_and_limits(h):
    h.setup()
    gate=threading.Event()
    started=threading.Event()
    def delay(*args):
        started.set()
        gate.wait(3)
        return result(calc())
    h.answer=delay
    d=h.analyze(h.photo('paper'))
    assert started.wait(2)
    h.control('pause')
    gate.set()
    assert h.wait(d,'failed')['data']['items']==[]
    h.control('set',enabled=True,photos=True,limit=5)
    doc=h.wait(h.analyze(h.photo()),'failed')
    assert '用完' in doc['data']['note'] and len(h.log)==5
    assert not h.desk()['errors']

def test_images_expire_and_reject_bad(h):
    addr=f'/api/tutor/photo?kind=photo&epoch={h.epoch}&nonce={uuid.uuid4().hex}'
    assert h.child.post(addr,content=b'%PDF-not-an-image').is_error
    assert h.child.post(addr,content=b'x'*6300000).status_code==413
    d=h.photo()
    h.invoke('tutor/withdraw',h.child,**ref(d))
    assert not h.desk()['pending']
    d=h.photo()
    p=h.t.path(d['id'])
    os.utime(p,(0,0))
    assert h.host.get('/api/parent/tutor/image/'+d['id']).status_code==404
    assert not p.exists() and not h.log


def test_approved_transfer_and_due(h):
    from datetime import timedelta
    h.setup()
    h.answer=lambda m,p,i:result(dict(num='1',prompt='37＋26 =',read='53'))
    d=h.wait(h.analyze(h.photo()))
    d['data']['items'][0]['review']='错'
    h.publish(d)
    h.invoke('tutor/fix',h.child,**ref(h.doc(d)),num='1',read='63')
    v=h.desk()['variants'][0]
    task=h.invoke('tutor/variant',h.child,**ref(v),num='1')
    q=ok(h.child.post('/api/study',json=task))['questions'][0]
    assert q['prompt']!='37＋26 ='
    assert h.event(q,answer=h.s.training.bank.cards[q['id']].q['answer'])['result']=='independent'
    now=h.s.store.clock()
    h.s.store.clock=lambda:now+timedelta(days=1)
    due=next(t for t in ok(h.child.get('/api/home'))['tasks'] if t.get('training')=='calc')
    assert len(due['items'])==1 and due['items'][0]!=q['id']
    assert h.s.training.bank.cards[due['items'][0]].target==h.s.training.bank.cards[q['id']].target

@pytest.mark.parametrize('interrupt',['restore','revoke','discard'])
def test_late_result(h,interrupt):
    h.setup()
    h.answer=lambda *args:result(calc())
    d=h.photo()
    hold,started=threading.Event(),threading.Event()
    def delayed(*args):
        started.set()
        hold.wait(4)
        return result(dict(num='1',prompt='37＋26 =',read='53'))
    before=h.host.get('/api/parent/backup').content
    h.answer=delayed
    d=h.analyze(d)
    assert started.wait(2)
    if interrupt=='revoke':ok(h.host.post('/api/parent/devices',json=dict(id=h.pair,allow=False)))
    if interrupt=='discard':h.invoke('parent/tutor/discard',**ref(d))
    if interrupt=='restore':ok(h.host.post('/api/parent/restore',content=before,headers={'x-confirm':'restore'}))
    hold.set()
    h.t.pool.shutdown()
    if interrupt=='discard':assert not h.profile()['docs']
    else:assert not h.doc(d)['data']['items'] and h.doc(d)['state'] in ('waiting','failed')

def test_fallback_on_missing_page(h):
    h.setup()
    def broken(*args):
        if len(h.log)==5:return result(calc())
        raise Unavailable('额度不足。')
    h.answer=broken
    d=h.wait(h.analyze(h.photo('paper'),2,M4,'1 2'))
    assert len(d['data']['items'])==1 and '额度不足' in d['data']['note']
    assert h.enter(h.generate(False,1))


def test_samples(h):
    from school.tutor_checks import cases,check
    h.setup()
    for sub in 'cme':
        samples=cases(sub)
        assert len(samples)==30 and len({i['prompt']+i['read'] for i in samples})>=28
        for group in range(3):
            block=samples[group*10:group*10+10]
            def reply(prompt,budget):
                assert 'expected' not in prompt
                return result(*(dict(num=i['num'],decision=i['expected']) for i in block))
            judged=check(sub,group,'judge',reply)
            assert len(judged)==10 and all(i['ok'] for i in judged)
            test_items=check(sub,group,'generate',lambda *a,**k:result(*(calc(n) for n in range(10))))
            assert len(test_items)==10 and all(i['ok'] for i in test_items)
    h.answer=lambda *args:result(*(dict(num=i['num'],decision=i['expected']) for i in samples[:10]))
    d=h.wait(h.invoke('parent/tutor/audit',subject='e',kind='judge',group=0,seed=uuid.uuid4().hex),'ready')
    assert '10 / 10' in d['data']['note'] and not h.desk()['errors']
    assert h.child.get('/api/tutor/result/'+d['id']).status_code==403

def test_safe_prompts_and_math():
    assert guard_hint('直接写 63','63','继续')=='继续'
    assert guard_hint('换成 ６３','63','继续')=='继续'
    assert guard_hint('就是 42','42 ｜ 30','继续')=='继续'
    assert issues(Item(num='1',prompt='9 × 7 =',answer='62',why='乘法').model_dump())
    assert issues(Item(num='2',prompt='选一个',kind='choice',options=['Door',' door '],answer='Door',why='词义').model_dump())
    assert collect('{"rows":[{"num":"1","q":"完整"},{"num":"2","q":"未完')==([{'num':'1','q':'完整'}],False)
    items=[from_model(dict(num=str(i),q='写词语',read=v),i) for i,v in enumerate(['公园','海洋'])]
    mark_photos(items,[dict(num=str(i),answer=v) for i,v in enumerate(['公园','海洋'])])
    assert all(x['decision']=='待核' for x in items)

