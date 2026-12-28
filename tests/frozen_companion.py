"""Check the shipped 1.5 app with only self-contained data, no system trust changes."""
import json
from pathlib import Path
import secrets
import socket
import sys
import tempfile
from frozen import boot
from frozen_training import ok


def run(exe):
    with tempfile.TemporaryDirectory(prefix='青团 手写语音 ') as folder:
        data=Path(folder)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        pin=secrets.token_hex(9)
        with boot(exe,data,port) as (_,c,info):
            assert ok(c.get('/api/ping'))['appVersion']=='1.5.1'
            assert 'microphone=(self)' in c.get('/').headers['permissions-policy']
            ok(c.get('/api/gate'))
            ok(c.post('/api/unlock',json={'action':'setup','pin':pin}))
            assert ok(c.get('/api/parent/network'))['address']==''
            cfg=ok(c.get('/api/parent/tutor'))
            assert not any(cfg[k] for k in ('ready','transcribe','dialogue','speak','handwriting'))
            catalog=ok(c.get('/api/toolbox'))
            assert len([v for v in catalog['hanzi'].values() if v['classes']])==1141
            assert catalog['words']['淹没']['py']=='yān mò'
            assert len(ok(c.get('/strokes/'+str(ord('没'))+'.json'))['strokes'])==7
            assert c.get(catalog['words']['淹没']['src']).content
            assert any(card['text']=='pumpkin' for card in catalog['english'])
            activity=ok(c.post('/api/study',json={'mix':'ma','quiz':True}))
            assert c.get('/api/toolbox').status_code==423
            key=activity['plan']['quiz']
            first=activity['questions'][0]
            items=json.loads((exe.parent/'_internal/content/courses.json').read_text('utf8'))['items']
            answer=items[first['id']]['answer']
            ok(c.post('/api/quiz/save',json={'epoch':activity['epoch'],'quiz':key,'work':first['work'],'answer':answer}))
            ok(c.post('/api/parent/stop'))
        with boot(exe,data,port) as (_,c,info):
            ok(c.get('/api/gate'))
            ok(c.post('/api/unlock',json={'pin':pin}))
            again=ok(c.post('/api/study',json={'resume':True}))
            assert again['questions'][0]['quizDraft']==answer
            assert again['plan']['quiz']==key and c.get('/api/toolbox').status_code==423
            ok(c.post('/api/quiz/submit',json={'quiz':key,'epoch':again['epoch'],'abandon':True}))
            q=ok(c.post('/api/study',json={'mix':'ma'}))['questions'][0]
            payload=dict(epoch=again['epoch'],work=q['work'],revision=0,conversation='a'*16,request='b'*16,text='可以给我一点提示吗')
            reply=ok(c.post('/api/assist/dialogue',json=payload))
            assert not reply['cloud'] and reply['question']['level']==1
            assert not ok(c.get('/api/parent/tutor'))['used']
            ok(c.post('/api/parent/stop'))
    print('PASS Windows 1.5.1 · dictionary, strokes, local audio, quiz across restart, guidance, no cloud')


if __name__=='__main__':run(Path(sys.argv[1]).resolve())

