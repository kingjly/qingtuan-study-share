"""Short parent sessions over trusted household connections. No remote account."""
from __future__ import annotations
import hashlib,secrets,time
from fastapi import Request,Response,HTTPException
from .storage import setting,set_value,one,rows,insist

DEVICE="qt_device"
PARENT="qt_parent"
YEAR=60*60*24*365
PARENT_TTL=30*60

def token():
    return secrets.token_urlsafe(32)

def checksum(value):
    return hashlib.sha256(value.encode()).hexdigest()

def password(pin,salt):
    return hashlib.pbkdf2_hmac('sha256',pin.encode('utf-8'),bytes.fromhex(salt),600000).hex()

def secure(req):
    return req.scope.get("scheme")=="https"

def cookie_name(req,key):
    # HTTP and HTTPS share a host. A LAN HTTP cookie must never authorize HTTPS.
    return "__Host-"+key if secure(req) else key

def device_key(req,secret):
    return ("tls:"+checksum("tls:"+secret)) if secure(req) else checksum(secret)

def session_key(req,secret=None):
    # A new child tab shares the cookie but does not hold this tab's management key.
    return checksum(("tls:" if secure(req) else "")+(secret or req.cookies.get(cookie_name(req,PARENT),""))+":"+req.headers.get('x-qt-tab',''))

def duration():
    return int(time.time())

def put_cookie(req,resp,key,secret,age):
    resp.set_cookie(cookie_name(req,key),secret,max_age=age,path="/" if secure(req) else "/api",
                    secure=secure(req),httponly=True,samesite="strict")

def clear_cookie(req,resp,key):
    resp.delete_cookie(cookie_name(req,key),path="/" if secure(req) else "/api",
                       secure=secure(req),httponly=True,samesite="strict")

def is_local(req):
    return bool(req.state.local)

def getdevice(c,req):
    return one(c,"SELECT * FROM devices WHERE token=? AND local=?",
               (device_key(req,req.cookies.get(cookie_name(req,DEVICE),"")),int(is_local(req))))

def require_local(req):
    insist(is_local(req),"这项操作需要在主机的本机地址进行。",403)

class Access:
    def __init__(self,storage):
        self.store=storage
    def active(self,c,req,device):
        session=one(c,"SELECT * FROM sessions WHERE token=? AND device=? AND expires>?",
                    (session_key(req),device["id"],duration()))
        return bool(session)
    def gate(self,req:Request,response:Response):
        with self.store.connect(True,True) as c:
            device=getdevice(c,req)
            local=is_local(req)
            setup=bool(setting(c,'secret'))
            now=duration()
            if not setup and not local:
                return dict(state="setup",local=False,parent=False,setup=False)
            if device and device['state']=='pending' and now-device['created']>600:
                c.execute("UPDATE devices SET state='expired' WHERE id=?",(device['id'],))
                device["state"]="expired"
            if not device:
                if not local:
                    count=c.execute("SELECT COUNT(*) FROM devices WHERE state='pending' AND created>?",(now-600,)).fetchone()[0]
                    insist(count<15,"正在等待的设备较多，请稍后再连接。",429)
                ua=req.headers.get('user-agent','').lower()
                name="主机浏览器" if local else "iPad" if "ipad" in ua else "手机" if "mobile" in ua else "平板或电脑"
                secret=token()
                ident=secrets.token_hex(10)
                pin=str(secrets.randbelow(900000)+100000)
                while one(c,"SELECT 1 FROM devices WHERE pin=? AND state='pending'",(pin,)):
                    pin=str(secrets.randbelow(900000)+100000)
                c.execute("INSERT INTO devices VALUES(?,?,?,?,?,?,?,?)",(ident,device_key(req,secret),name,pin,int(local),'ok' if local else 'pending',now,now))
                put_cookie(req,response,DEVICE,secret,YEAR)
                device=one(c,"SELECT * FROM devices WHERE id=?",(ident,))
            c.execute("UPDATE devices SET seen=? WHERE id=?",(now,device['id']))
            parent=device['state']=='ok' and self.active(c,req,device)
            return dict(state=device["state"],local=local,parent=parent,setup=setup,
                pin=device["pin"] if device["state"]=="pending" else None)
    def require(self,req:Request,parent=False,local=False):
        if local:require_local(req)
        with self.store.connect(True) as c:
            d=getdevice(c,req)
            insist(d and d["state"]=="ok","请先在主机确认这台设备。",401)
            if parent:
                insist(self.active(c,req,d),"请重新输入家长口令。",403)
            return d
    def unlock(self,req,resp,pin,action,old=""):
        device=self.require(req,action=="change",action=="change")
        addr=req.client.host
        now=duration()
        denied=False
        with self.store.connect(True,True) as c:
            stored=setting(c,"secret")
            c.execute("DELETE FROM sessions WHERE expires<=?",(now,))
            c.execute("DELETE FROM fails WHERE at<?",(now-180,))
            insist(c.execute("SELECT COUNT(*) FROM fails WHERE ip=?",(addr,)).fetchone()[0]<6,
                "连续多次输入有误，请 3 分钟后再试。",429)
            if action=="setup":
                require_local(req)
                insist(not stored,"已设置口令，请返回解锁。",409)
            else:
                insist(stored,"请先在电脑上设置家长口令。")
                test=old if action=="change" else pin
                denied=not secrets.compare_digest(stored,password(test,setting(c,'salt')))
            if denied:
                c.execute("INSERT INTO fails VALUES(?,?)",(addr,now))
            else:
                if action in ('setup','change'):
                    insist(6<=len(pin.strip())<=80,"口令需要 6 到 80 个字符。")
                    salt=secrets.token_hex(16)
                    set_value(c,'secret',password(pin,salt))
                    set_value(c,'salt',salt)
                    c.execute("DELETE FROM sessions")
                c.execute("DELETE FROM fails WHERE ip=?",(addr,))
                c.execute("DELETE FROM sessions WHERE device=?",(device["id"],))
                secret=token()
                c.execute("INSERT INTO sessions VALUES(?,?,?)",(session_key(req,secret),device['id'],now+PARENT_TTL))
                put_cookie(req,resp,PARENT,secret,PARENT_TTL)
        insist(not denied,"家长口令不对，请再试一次。",403)
        return dict(ok=True)
    def logout(self,req,resp,forget=False):
        with self.store.connect(True,True) as c:
            removed=c.execute("DELETE FROM sessions WHERE token=?",(session_key(req),))
            if removed.rowcount or forget:clear_cookie(req,resp,PARENT)
            if forget:
                d=getdevice(c,req)
                if d:
                    c.execute("DELETE FROM sessions WHERE device=?",(d['id'],))
                    c.execute("UPDATE devices SET state='revoked' WHERE id=?",(d['id'],))
                clear_cookie(req,resp,DEVICE)
        return dict(ok=True)
    def devices(self):
        with self.store.connect(True,True) as c:
            now=duration()
            c.execute("UPDATE devices SET state='expired' WHERE state='pending' AND created<?",(now-600,))
            return rows(c,"""SELECT id,label,pin,state,created,seen,token LIKE 'tls:%' AS secure FROM devices WHERE local=0
                         AND state IN ('ok','pending') ORDER BY created DESC""")
    def permit(self,ident,allow,label):
        with self.store.connect(True,True) as c:
            d=one(c,"SELECT * FROM devices WHERE id=? AND local=0",(ident,))
            insist(d,"请刷新设备列表。",404)
            if allow:
                insist(d["state"]=="pending" and duration()-d["created"]<=600,"配对已经过期，请在设备上重新申请。")
                c.execute("UPDATE devices SET state='ok',label=? WHERE id=?",(label.strip() or d['label'],ident))
            else:
                c.execute("DELETE FROM sessions WHERE device=?",(ident,))
                c.execute("UPDATE devices SET state='revoked' WHERE id=?",(ident,))
        return dict(ok=True)

