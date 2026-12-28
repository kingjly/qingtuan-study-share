"""One fixed OpenDesign endpoint. Only sanitized usage metadata may leave this module."""
import base64, http.client, io, json, re, secrets, ssl, time
from PIL import Image,ImageDraw,ImageOps
from .storage import compact,setting,set_value,insist

FLASH='deepseek-v4.1-flash'
M4='minimax-m4'
MODELS=(FLASH,M4)
MIMO='mimo-v2.6-flash'
SPEECH='byteplus-tts-2'
MEDIA={
    'handwriting':(FLASH,'手写转录','image'),
    'transcribe':(MIMO,'录音转写',None),
    'dialogue':(FLASH,'题内对话','text'),
    'speak':(SPEECH,'云端朗读',None),
}
MEDIA_OFF=dict.fromkeys(MEDIA,False)
DEFAULT=dict(enabled=False,photos=False,limit=30,caps={},**MEDIA_OFF)
class Unavailable(Exception):
    pass

def protect(token):
    try:
        import win32crypt
        return base64.b64encode(win32crypt.CryptProtectData(token.encode('ascii'),'青团学堂',None,None,None,1)).decode()
    except Exception:
        raise Unavailable('当前系统不能使用 Windows 账户加密，未保存密钥。') from None

def unlock(blob):
    try:
        import win32crypt
        return win32crypt.CryptUnprotectData(base64.b64decode(blob),None,None,None,1)[1].decode('ascii')
    except Exception:
        raise Unavailable('请在原 Windows 账户使用，或在主机重新配置密钥。') from None

def preferences(c):
    return {**DEFAULT,**json.loads(setting(c,'tutor.settings','{}'))}

def media_allowed(cfg,feature):
    model,_,cap=MEDIA[feature]
    return bool(cfg['enabled'] and cfg[feature] is True and
                (not cap or cfg['caps'].get(model,{}).get(cap)))

def clean_picture(data):
    try:
        with Image.open(io.BytesIO(data),formats=['JPEG','PNG','WEBP']) as im:
            if im.width*im.height>16000000 or min(im.size)<40 or getattr(im,'n_frames',1)!=1:raise ValueError
            image=ImageOps.exif_transpose(im).convert('RGB')
            image.thumbnail((2400,2800))
            out=io.BytesIO()
            image.info.clear()
            image.save(out,'JPEG',quality=93,subsampling=0)
            raw=out.getvalue()
            if len(raw)>6*1024*1024:raise ValueError
            return raw
    except Exception:
        insist(False,'请选用清晰的单张 JPG、PNG 或 WebP，裁小后重试。')

def challenge():
    code=str(100000+secrets.randbelow(900000))
    im=Image.new('RGB',(180,42),'white')
    ImageDraw.Draw(im).text((14,3),code,font_size=32,fill='black')
    out=io.BytesIO()
    im.resize((720,168)).save(out,'JPEG',quality=95)
    return code,out.getvalue()

def transport(token,model,prompt,picture,budget):
    content=[{'type':'text','text':prompt}]
    if model==MIMO:
        content.append({'type':'input_audio','input_audio':{'format':'wav','data':base64.b64encode(picture).decode('ascii')}})
    elif picture:
        url='data:image/jpeg;base64,'+base64.b64encode(picture).decode('ascii')
        content.append({'type':'image_url','image_url':{'url':url}})
    request=dict(model=model,messages=[dict(role='user',content=content)],max_tokens=budget)
    # Short, child-facing requests must return before the exercise page times out.
    # Existing key probes and worksheet jobs use 2048 or more output tokens.
    quick=model==MIMO or (model==FLASH and budget<=1800)
    if quick:request['reasoning_effort']='low'
    body=compact(request)
    conn=http.client.HTTPSConnection('amr-link.open-design.ai',timeout=25 if quick else 105,context=ssl.create_default_context())
    try:
        conn.request('POST','/v1/chat/completions',body.encode('utf8'),
                     {'Content-Type':'application/json','Authorization':'Bearer '+token})
        res=conn.getresponse()
        if res.status!=200:
            msg={401:'密钥未通过验证',402:'当前额度不足',403:'模型权限不足',429:'请求太多，请稍后再试'}
            raise Unavailable(msg.get(res.status,'模型服务暂不可用')+'。')
        payload=json.loads(res.read(2_000_000))
        if payload.get('model') and model not in payload['model']:raise Unavailable('模型返回名称不符，已暂停本次请求。')
        msg=payload['choices'][0]['message'].get('content') or ''
        if isinstance(msg,list):msg=''.join(p.get('text','') for p in msg if isinstance(p,dict))
        txt=re.sub('<think>.*?</think>','',msg,flags=re.S).replace(token,'[已隐藏]').strip()
        u=payload.get('usage') or {}
        return txt[:90000],int(u.get('total_tokens') or 0)
    except Unavailable:raise
    except (TimeoutError,OSError):raise Unavailable('网络暂时不可用或等待超时，保留本地记录。') from None
    except Exception:raise Unavailable('模型没有返回可用的数据。') from None
    finally:conn.close()

class Router:
    def __init__(self,study):
        self.study=study
        self.store=study.store
        self.transport=transport
        self.secret=self.store.root/'opendesign.dpapi'
        with self.store.connect(True,True) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS tutor_usage(
              id TEXT PRIMARY KEY, day TEXT, model TEXT, kind TEXT, elapsed INTEGER, tokens INTEGER, result TEXT)""")
            c.execute("UPDATE tutor_usage SET result='已中断' WHERE result='处理中'")
            c.execute("DELETE FROM tutor_usage WHERE date(day)<date(?,'-30 days')",(study.today(),))

    def info(self,parent=False):
        with self.store.connect(True) as c:
            cfg=preferences(c)
            today=self.study.today()
            count=c.execute("SELECT count(*) FROM tutor_usage WHERE day=?",(today,)).fetchone()[0]
            ready=self.secret.is_file()
            result=dict(enabled=ready and cfg['enabled'],text=bool(cfg['caps'].get(FLASH,{}).get('text')),photos=ready and cfg['enabled'] and cfg['photos'],
                        remaining=max(0,cfg['limit']-count))
            result.update({key:ready and media_allowed(cfg,key) for key in MEDIA})
            if parent:
                log=[dict(r) for r in c.execute('SELECT model,kind,elapsed,tokens,result FROM tutor_usage WHERE day=? ORDER BY rowid DESC LIMIT 30',(today,))]
                result.update(ready=ready,limit=cfg['limit'],used=count,caps=cfg['caps'],usage=log)
            return result

    def token(self):
        try:return unlock(self.secret.read_bytes())
        except OSError:raise Unavailable('请在主机重新配置密钥。') from None

    def call(self,model,kind,prompt,picture=None,token=None,guard=None,budget=4200):
        insist(model in MODELS,'未授权的模型。')
        def send(secret,receipt):
            return self.transport(secret,model,prompt,picture,budget)
        return self._meter(model,kind,guard,send,token=token,picture=picture)

    def media(self,feature,guard,send):
        """Use the existing ledger and key. Callers cannot select another provider or model."""
        insist(feature in MEDIA,'未授权的功能。')
        model,kind,_=MEDIA[feature]
        return self._meter(model,kind,guard,send,feature=feature)

    def _meter(self,model,kind,guard,send,*,token=None,picture=None,feature=None):
        with self.store.lock:
            if guard:guard()
            with self.store.connect(True,True) as c:
                cfg=preferences(c)
                if feature:
                    if not media_allowed(cfg,feature):
                        raise Unavailable('这项功能尚未开启或未通过测试，请家长在主机检查。')
                    token=self.token()
                elif not token:
                    if not cfg['enabled'] or (picture and not cfg['photos']):
                        raise Unavailable('家长已暂停这项辅导。')
                    if not cfg['caps'].get(model,{}).get('image' if picture else 'text'):
                        raise Unavailable('这项能力未通过测试，请家长在主机检查。')
                    token=self.token()
                day=self.study.today()
                used=c.execute('SELECT count(*) FROM tutor_usage WHERE day=?',(day,)).fetchone()[0]
                if used>=cfg['limit']:raise Unavailable('今天的云端次数已用完，先做本地练习吧。')
                receipt=secrets.token_hex(16)
                c.execute('INSERT INTO tutor_usage VALUES(?,?,?,?,0,0,?)',(receipt,day,model,kind,'处理中'))
        start=time.monotonic()
        outcome='请求中断'
        total=0
        try:
            result,total=send(token,receipt)
            outcome='已返回' if result else '返回为空'
            return result
        except Unavailable as e:
            outcome=str(e)
            raise
        finally:
            with self.store.connect(True,True) as c:
                c.execute("UPDATE tutor_usage SET result=?,elapsed=?,tokens=? WHERE id=?",
                          (outcome,round((time.monotonic()-start)*1000),total,receipt))
    def test(self,token,guard,progress):
        blob=protect(token)
        caps={}
        for model in MODELS:
            cap={}
            for mode in ['text','image']:
                label='图片' if mode=='image' else '文字'
                progress(model+' · '+label+'测试中')
                number,pic=challenge() if mode=='image' else (str(100000+secrets.randbelow(900000)),None)
                ask='请只输出图片里的六位数字。' if pic else '原样返回以下六位数字，不要解释。'+number
                try:
                    out=self.call(model,'连通测试',ask,pic,token,guard,2048)
                    cap[mode]=re.sub(r'\D','',out)==number
                    if not cap[mode]:cap[mode+'Error']='未读对测试码'
                except Unavailable as ex:
                    cap[mode]=False
                    cap[mode+'Error']=str(ex)
                    if '密钥未通过' in str(ex) or '次数已用完' in str(ex) or '额度不足' in str(ex):raise
            caps[model]=cap
        if not any(x['text'] or x['image'] for x in caps.values()):
            msg=next(iter(caps.values())).get('textError','未通过测试')
            raise Unavailable(msg+' 原配置保持不变。')
        with self.store.lock:
            guard()
            with self.store.connect(True,True) as c:
                pending=self.secret.with_suffix('.new')
                pending.write_bytes(blob.encode('ascii'))
                pending.replace(self.secret)
                set_value(c,'tutor.settings',compact(dict(preferences(c),enabled=False,photos=False,caps=caps,**MEDIA_OFF)))
        return caps

