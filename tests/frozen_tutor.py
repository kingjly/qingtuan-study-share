"""Test the frozen Windows program in an isolated folder. Never enable an external model."""
from frozen import boot
from frozen_training import ok,ROOT
from pathlib import Path
import io,json,socket,sys,tempfile,uuid
from PIL import Image

def exercise(exe):
    lessons=json.loads((ROOT/'content/courses.json').read_text('utf8'))['lessons']
    end=next(k for k in lessons if k.startswith('ma0901'))
    lesson=next(k for k in lessons if k.startswith('ma0104'))
    with tempfile.TemporaryDirectory(prefix='验收 1.4 ') as root:
        data=Path(root)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        pin=uuid.uuid4().hex
        with boot(exe,data,port) as (_,c,meta):
            ok(c.get('/api/gate'))
            ok(c.post('/api/unlock',json={'pin':pin,'action':'setup'}))
            ok(c.post('/api/parent/position',json=dict(subject='m',lesson=end)))
            info=ok(c.get('/api/parent/tutor'))
            assert not info['ready'] and info['used']==0
            epoch=info['epoch']
            photo=io.BytesIO()
            Image.new('RGB',(620,242),'white').save(photo,'PNG')
            d=ok(c.post('/api/tutor/photo',params=dict(kind='photo',epoch=epoch,nonce=uuid.uuid4().hex),content=photo.getvalue()))
            image=c.get('/api/parent/tutor/image/'+d['id']).content
            assert image.startswith(b'\xff\xd8')
            draft=ok(c.post('/api/parent/tutor/generate',json=dict(lesson=lesson,topic='times',scope='topic',epoch=epoch,amount=3,seed=uuid.uuid4().hex)))
            key=draft['id']
            items=ok(c.get('/api/parent/tutor/doc/'+key))['data']['items']
            assert len(items)==3
            assert '数学上册' in draft['title'] and '乘法' in draft['title']
            day=ok(c.get('/api/home'))['day']
            task=ok(c.post('/api/parent/tutor/publish',json=dict(id=key,version=draft['version'],epoch=epoch,lesson=lesson,topic='times',items=items,day=day,checked=True)))
            assert image not in c.get('/api/parent/backup').content
            assert c.post('/api/parent/stop').is_success
        with boot(exe,data,port) as (_,c,meta):
            ok(c.get('/api/gate'))
            assert c.get('/api/parent/tutor').status_code==403
            ok(c.post('/api/unlock',json={'pin':pin}))
            assert ok(c.get('/api/parent/tutor'))['used']==0
            assert ok(c.get('/api/parent/tutor/doc/'+key))['state']=='published'
            assigned=next(t for t in ok(c.get('/api/home'))['tasks'] if t['id']==task['task'])
            assert assigned['tutorDoc']==key and assigned['tutorOrigin']=='本地组题'
            assert c.get('/api/parent/tutor/image/'+d['id']).content==image
            assert len(ok(c.post('/api/study',json=dict(task=task['task'])))['questions'])==3
            assert c.post('/api/parent/stop').is_success
        print('PASS Windows 1.5.1 · local photo, generated task, restart, zero provider calls')
if __name__=='__main__':exercise(Path(sys.argv[1]).resolve())

