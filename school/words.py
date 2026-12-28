"""Lesson-specific recognition, writing and family dictation self-checks."""
import json,re
from .storage import compact,one,insist

def load(c,key,default):
    v=one(c,"SELECT value FROM meta WHERE name=?",(key,))
    return json.loads(v['value']) if v else default

def save(c,key,value):
    c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(key,compact(value)))

def state(study,c,book):
    groups=study.pack.get('characters',{}).get(book,[])
    insist(groups,'没有找到这册的字词表。')
    return dict(groups=groups,papers={k:v for k,v in study.pack.get('papers',{}).items() if k.startswith(book)},sheet=load(c,'sheet:'+book,[]),marks=load(c,'marks:'+book,{}),
                epoch=study.store.epoch)

def sheet(study,c,book,words,epoch,previous):
    view=state(study,c,book)
    insist(view['epoch']==epoch and view['sheet']==previous,'听写单已更新，请刷新后再改。',409)
    unique=list(dict.fromkeys(words))
    insist(all(re.fullmatch('[一-鿿]{1,8}',s) for s in unique),'每项请填一到八个汉字，用空格或逗号隔开。')
    save(c,'sheet:'+book,unique)
    # Retain checks for terms carried over, drop marks when removed.
    save(c,'marks:'+book,{k:v for k,v in view['marks'].items() if not k.startswith('teacher/') or k[8:] in unique})
    return state(study,c,book)

def mark(study,c,book,key,value,epoch):
    view=state(study,c,book)
    insist(view['epoch']==epoch,'家庭数据已变动，请重新打开字词表。',410)
    valid={'teacher/'+v for v in view['sheet']}
    valid.update(g['codes'][0]+'/'+kind+'/'+v for g in view['groups']
                 for kind in ('read','poly','write','words') for v in g[kind])
    insist(key in valid,'字词表有变化，请刷新后再练。',409)
    marks=view['marks']
    if value:marks[key]=value
    else:marks.pop(key,None)
    save(c,'marks:'+book,marks)
    return marks

