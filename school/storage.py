"""Family learning store. Credentials and device tokens never enter a downloaded backup."""
from __future__ import annotations
from contextlib import contextmanager,closing
from datetime import datetime,timezone,timedelta
import json,os,secrets,sqlite3,sys,tempfile,threading
from pathlib import Path
from fastapi import HTTPException

BASE = Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))
CN_TIME=timezone(timedelta(hours=8))
SCHEMA=4
APP=1364478541

def at_home():
    return datetime.now(CN_TIME)

def default_dir():
    return Path(os.environ.get("LOCALAPPDATA",Path.home())) / "QingtuanStudy"

def compact(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'))

def insist(condition,detail,status=400):
    if not condition:
        raise HTTPException(status,detail)

def asdict(row):
    return dict(row) if row else None

def rows(conn,sql,args=()):
    return [dict(r) for r in conn.execute(sql,args)]

def one(conn,sql,args=()):
    return asdict(conn.execute(sql,args).fetchone())

# Separate task definitions, per-attempt evidence and next-review state. No changes to old IDs.
TUTOR_DDL = """
CREATE TABLE IF NOT EXISTS tutor_docs(
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, state TEXT NOT NULL, model TEXT NOT NULL, 
 version INTEGER NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
 owner TEXT NOT NULL, data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tutor_cards(id TEXT PRIMARY KEY, doc TEXT NOT NULL REFERENCES tutor_docs(id), card TEXT NOT NULL);
"""
FOCUS_DDL = """
CREATE TABLE IF NOT EXISTS focus_sets (
 id TEXT PRIMARY KEY, day TEXT NOT NULL, source TEXT NOT NULL, config TEXT NOT NULL,
 fixed TEXT, created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS focus_dates ON focus_sets(day,source);
CREATE TABLE IF NOT EXISTS focus_log (
 work TEXT PRIMARY KEY REFERENCES work(id), target TEXT NOT NULL, topic TEXT NOT NULL,
 lane TEXT NOT NULL, label TEXT NOT NULL, form TEXT NOT NULL, face TEXT NOT NULL,
 deep INTEGER NOT NULL, selfmark TEXT, verdict TEXT, mistake TEXT, checked TEXT
);
CREATE INDEX IF NOT EXISTS focus_target ON focus_log(target);
CREATE TABLE IF NOT EXISTS focus_progress (
 target TEXT PRIMARY KEY, work TEXT NOT NULL, day TEXT NOT NULL, face TEXT NOT NULL,
 grade INTEGER NOT NULL, due TEXT NOT NULL, deep INTEGER NOT NULL, correct INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS focus_checks (
 work TEXT NOT NULL, day TEXT NOT NULL, verdict TEXT NOT NULL, mistake TEXT, at TEXT NOT NULL,
 PRIMARY KEY(work,day)
);
"""
DDL = """
CREATE TABLE IF NOT EXISTS meta (name TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versions (version TEXT PRIMARY KEY, books TEXT NOT NULL, first_seen TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS positions (subject TEXT PRIMARY KEY,lesson TEXT NOT NULL,caption TEXT NOT NULL,version TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS books (book TEXT PRIMARY KEY,edition TEXT NOT NULL,status TEXT NOT NULL, checked TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tasks (
 id TEXT PRIMARY KEY, day TEXT NOT NULL, lesson TEXT NOT NULL, stage TEXT NOT NULL, cycle INTEGER NOT NULL,
 items TEXT NOT NULL, caption TEXT NOT NULL, created TEXT NOT NULL, source TEXT NOT NULL, note TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS scheduled ON tasks(day,created);
CREATE TABLE IF NOT EXISTS work (
 id TEXT PRIMARY KEY, day TEXT NOT NULL, stage TEXT NOT NULL, cycle INTEGER NOT NULL, item TEXT NOT NULL,
 lesson TEXT NOT NULL, subject TEXT NOT NULL, point TEXT NOT NULL, skill TEXT NOT NULL,
 kind TEXT NOT NULL, caption TEXT NOT NULL, version TEXT NOT NULL, snapshot TEXT NOT NULL,
 level INTEGER NOT NULL DEFAULT 0, tries INTEGER NOT NULL DEFAULT 0, opened TEXT NOT NULL,
 finished TEXT, result TEXT, updated TEXT NOT NULL,
 UNIQUE(day,stage,cycle,item)
);
CREATE INDEX IF NOT EXISTS by_time ON work(finished);
CREATE INDEX IF NOT EXISTS by_skill ON work(point,updated);
CREATE TABLE IF NOT EXISTS attempts (
 id TEXT PRIMARY KEY, work TEXT NOT NULL REFERENCES work(id), answer TEXT NOT NULL,
 correct INTEGER NOT NULL, help INTEGER NOT NULL, at TEXT NOT NULL, num INTEGER NOT NULL, UNIQUE(work,num)
);
CREATE INDEX IF NOT EXISTS tried ON attempts(at);
CREATE TABLE IF NOT EXISTS mistakes (
 work TEXT PRIMARY KEY REFERENCES work(id), opened TEXT NOT NULL,
 solved_by TEXT REFERENCES work(id), solved TEXT
);
CREATE TABLE IF NOT EXISTS checks (
 work TEXT PRIMARY KEY REFERENCES work(id), verdict TEXT NOT NULL, at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS guidance (
 work TEXT NOT NULL REFERENCES work(id), level INTEGER NOT NULL, reason TEXT NOT NULL,
 at TEXT NOT NULL, PRIMARY KEY(work,level)
);
CREATE INDEX IF NOT EXISTS supported ON guidance(at);
CREATE TABLE IF NOT EXISTS check_history (
 work TEXT NOT NULL REFERENCES work(id), day TEXT NOT NULL, verdict TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY(work,day)
);
CREATE INDEX IF NOT EXISTS checked ON check_history(at);
CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY,payload TEXT NOT NULL,reply TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS resume (
 id INTEGER PRIMARY KEY CHECK(id=1), day TEXT NOT NULL, plan TEXT NOT NULL, updated TEXT NOT NULL
);
"""
ACCESS = """
CREATE TABLE IF NOT EXISTS preferences(name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS devices (
 id TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL, label TEXT NOT NULL, pin TEXT NOT NULL,
 local INTEGER NOT NULL, state TEXT NOT NULL, created INTEGER NOT NULL, seen INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions(
 token TEXT PRIMARY KEY, device TEXT NOT NULL REFERENCES devices(id), expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS fails (ip TEXT NOT NULL, at INTEGER NOT NULL);
"""

def setting(db,name,default=None):
    hit=db.execute("SELECT value FROM preferences WHERE name=?",(name,)).fetchone()
    return hit[0] if hit else default

def set_value(db,name,value):
    db.execute("INSERT OR REPLACE INTO preferences VALUES (?,?)",(name,value))

class Storage:
    def __init__(self,root:Path,pack:dict,clock=at_home):
        self.root=Path(root).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.db=self.root/'study.sqlite3'
        self.auth=self.root/'devices.sqlite3'
        self.lock=threading.RLock()
        self.clock=clock
        self.pack=pack
        self._init()
        with self.connect(True,True) as c:
            self.epoch=setting(c,"epoch") or secrets.token_hex(16)
            set_value(c,"epoch",self.epoch)

    def _init(self):
        from .learning import pack_identity
        with self.connect(True) as c:
            c.executescript(ACCESS)
        with self.connect() as c:
            schema=c.execute('PRAGMA user_version').fetchone()[0]
            if schema not in (0,1,2,3,SCHEMA):
                raise ValueError('学习库版本与程序不匹配，请使用原来的程序。')
            version=pack_identity(self.pack)
            if schema:
                old=c.execute("SELECT value FROM meta WHERE name='pack'").fetchone()
                if schema<SCHEMA or (old and old[0]!=version):
                    self.keep_backup('更新前')
            c.executescript(DDL+FOCUS_DDL+TUTOR_DDL)
            if schema==1:
                c.execute("INSERT OR IGNORE INTO check_history SELECT work,substr(at,1,10),verdict,at FROM checks")
                # Older activity snapshots carry a final level, without timestamps for each hint.
                for r in c.execute("SELECT id,updated,level FROM work WHERE level>0").fetchall():
                    for level in range(1,r['level']+1):
                        c.execute("INSERT OR IGNORE INTO guidance VALUES(?,?,?,?)",(r['id'],level,'legacy',r['updated']))
            c.execute(f'PRAGMA user_version={SCHEMA}')
            c.execute(f'PRAGMA application_id={APP}')
            c.execute("INSERT OR IGNORE INTO versions VALUES(?,?,?)",(version,compact(self.pack['books']),self.clock().isoformat()))
            c.execute("INSERT OR REPLACE INTO meta VALUES('pack',?)",(version,))

    @contextmanager
    def connect(self,auth=False,write=False):
        with self.lock,closing(sqlite3.connect(self.auth if auth else self.db,timeout=10)) as c:
            c.row_factory=sqlite3.Row
            c.execute('PRAGMA trusted_schema=OFF')
            c.execute('PRAGMA foreign_keys=ON')
            if write:
                c.execute("BEGIN IMMEDIATE")
            with c:
                yield c

    def _copy(self,target:Path):
        with self.lock,closing(sqlite3.connect(self.db)) as src,closing(sqlite3.connect(target)) as dest:
            src.backup(dest)
    def keep_backup(self,tag):
        loc=self.root/'backups'
        loc.mkdir(exist_ok=True)
        target=loc/f"{tag}-{self.clock():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}.sqlite3"
        self._copy(target)
        return target

    @contextmanager
    def temporary(self):
        with tempfile.TemporaryDirectory(dir=self.root) as d:
            yield Path(d)/"family.sqlite3"

    def download(self):
        with self.temporary() as p:
            self._copy(p)
            return p.read_bytes()
    
    @staticmethod
    def validate(c,live):
        c.execute('PRAGMA trusted_schema=OFF')
        c.execute('PRAGMA query_only=ON')
        schema=c.execute("PRAGMA user_version").fetchone()[0]
        checks=[schema in (1,2,3,SCHEMA),
                c.execute("PRAGMA application_id").fetchone()[0]==APP,
                c.execute("PRAGMA integrity_check(1)").fetchone()[0]=='ok',
                c.execute("PRAGMA foreign_key_check").fetchone() is None]
        sql="SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY name"
        ignore={'guidance','check_history','supported','checked'} if schema==1 else set()
        if schema<3 and not c.execute("SELECT 1 FROM sqlite_master WHERE name='focus_log'").fetchone():
            ignore.update({'focus_sets','focus_dates','focus_log','focus_target','focus_progress','focus_checks'})
        if schema<4 and not c.execute("SELECT 1 FROM sqlite_master WHERE name='tutor_docs'").fetchone():
            ignore.update({'tutor_docs','tutor_cards'})
        checks.append(list(c.execute(sql))==[tuple(r) for r in live.execute(sql) if r['name'] not in ignore])
        insist(all(checks),"备份不完整或版本不同，当前学习记录没有改变。")
        row=c.execute("SELECT value FROM meta WHERE name='pack'").fetchone()
        insist(row and c.execute("SELECT 1 FROM versions WHERE version=?",row).fetchone(),"备份缺少课程版本。")
        if schema>=4:
            for doc, in c.execute('SELECT data FROM tutor_docs'):
                insist(isinstance(json.loads(doc),dict),'辅导记录不完整。')
            for raw, in c.execute('SELECT card FROM tutor_cards'):
                data=json.loads(raw)
                insist(isinstance(data,dict) and isinstance(data.get('q'),dict) and all(k in data['q'] for k in ('id','kind','lesson','prompt','skill','why')),'新题记录不完整。')
        if schema>=3:
            for config,fixed in c.execute('SELECT config,fixed FROM focus_sets'):
                insist(isinstance(json.loads(config),dict) and (fixed is None or isinstance(json.loads(fixed),list)), '专项记录格式异常。')
        for table,col in [('work','snapshot'),('tasks','items'),('resume','plan'),('versions','books'),('receipts','reply')]:
            for info, in c.execute(f"SELECT {col} FROM {table}"):
                data=json.loads(info)
                if table=='work':
                    insist(isinstance(data,dict) and all(k in data for k in ('id','prompt','kind','skill','lesson','why')),"备份中的题目已损坏。")
                elif table=='tasks':
                    insist(isinstance(data,list) and all(isinstance(v,str) for v in data),"任务数据损坏。")
                else:insist(isinstance(data,dict),"备份结构异常。")
    def restore(self,raw:bytes):
        insist(raw.startswith(b'SQLite format 3\x00'),"请选择青团学堂下载的完整备份。")
        with self.lock,self.temporary() as temp:
            temp.write_bytes(raw)
            try:
                with closing(sqlite3.connect(temp.as_uri()+'?mode=ro&immutable=1',uri=True)) as src, self.connect() as live:
                    self.validate(src,live)
            except (ValueError,TypeError,sqlite3.Error,RecursionError):
                raise HTTPException(400,"备份已损坏，原来的学习记录仍保留。")
            backup=self.keep_backup('恢复前')
            try:
                os.replace(temp,self.db)
                self._init()
                new_epoch=secrets.token_hex(16)
                with self.connect(True,True) as c:
                    set_value(c,'epoch',new_epoch)
                    c.execute('DELETE FROM sessions WHERE device IN (SELECT id FROM devices WHERE local=0)')
                self.epoch=new_epoch
            except Exception:
                import shutil
                shutil.copyfile(backup,self.db)
                raise
            return backup.name

