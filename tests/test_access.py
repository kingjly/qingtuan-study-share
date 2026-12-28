from fastapi.testclient import TestClient
import pytest
from school.web import create_app

class TestNetwork:
    def allows(self,server,client):
        return server=="192.168.10.2" and client.startswith("192.168.10.")

def device(app,remote=False):
    addr="192.168.10.2" if remote else "127.0.0.1"
    return TestClient(app,base_url='http://'+addr,client=('192.168.10.9' if remote else addr,34567),headers={'x-qingtuan':'home'})

def test_access_and_cross_device(tmp_path):
    app=create_app(tmp_path,network=TestNetwork())
    parent=device(app)
    child=device(app,True)
    assert parent.get('/api/gate').json()['setup']==False
    assert child.get('/api/gate').json()['state']=='setup'
    assert child.get('/api/home').status_code==401
    assert child.post('/api/unlock',json={'pin':'111111','action':'setup'}).status_code==401
    assert parent.post('/api/unlock',json={'pin':'mysecret','action':'setup'}).is_success
    assert parent.get('/api/gate').json()['parent']
    enc=child.get('/api/gate').json()
    assert enc['state']=='pending'
    devices=parent.get('/api/parent/devices').json()
    assert devices[0]['pin']==enc['pin']
    req={'id':devices[0]['id'],'allow':True}
    assert parent.post('/api/parent/devices',json=req).is_success
    assert child.get('/api/gate').json()['state']=='ok'
    home=child.get('/api/home').json()
    assert child.get('/api/parent/backup').status_code==403
    assert child.post('/api/parent/position',json={'subject':'m','lesson':''}).status_code==403
    for t in home['tasks']:
        q=child.post('/api/study',json={'task':t['id']}).json()['questions'][0]
        answer=app.state.study.items[q['id']]['answer']
        data=dict(id='idempotent-'+q['id'],work=q['work'],revision=0,how='try',answer=answer)
        assert child.post('/api/event',json=data).json()['status']=='saved'
        assert parent.post('/api/event',json=data).json()['status']=='replayed'
    assert [t['done'] for t in parent.get('/api/home').json()['tasks']]==[1,1,1]
    assert child.post('/api/unlock',json={'pin':'mysecret'}).is_success
    assert child.get('/api/parent/overview').is_success
    assert child.get('/api/parent/backup').status_code==403
    assert parent.post('/api/parent/devices',json=req|{'allow':False}).is_success
    assert child.get('/api/home').status_code==401
    assert child.get('/api/parent/overview').status_code==401
    saved=parent.get('/api/parent/backup').content
    assert saved.startswith(b'SQLite')
    assert parent.post('/api/parent/restore',content=saved,headers={'x-confirm':'restore'}).is_success
    assert parent.post('/api/lock').is_success
    assert parent.get('/api/parent/overview').status_code==403
    new=device(create_app(tmp_path))
    assert new.get('/api/gate').json()['setup']
    assert [t['done'] for t in new.get('/api/home').json()['tasks']]==[1,1,1]

def test_position_and_book_are_saved_together(tmp_path):
    app=create_app(tmp_path)
    client=device(app)
    assert client.get('/api/ping').json()['needsSetup']
    client.get('/api/gate')
    assert client.post('/api/unlock',json={'pin':'localpass','action':'setup'}).is_success
    assert not client.get('/api/ping').json()['needsSetup']
    lesson=app.state.study.bycode['ca0302']
    def save(book,lesson,status):
        return client.post('/api/parent/book',json=dict(book=book,lesson=lesson,status=status))
    def read():return client.get('/api/parent/overview').json()
    assert save('ca',lesson,'match').is_success
    before=read()
    assert before['positions']['c']['lesson']==lesson
    assert save('cb',lesson,'match').status_code==400
    assert save('ca','bad_id','unknown').is_error
    assert read()==before
    assert save('cb',None,'different').is_success
    assert read()['positions']==before['positions']
    assert save('ca',None,'different').is_success
    assert not read()['positions']
    assert save('ca',lesson,'match').is_success
    assert read()['positions']==before['positions']
    assert save('ca','','match').is_success
    assert not read()['positions']

