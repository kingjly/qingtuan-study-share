from dataclasses import replace
import socket
import time
import httpx
import pytest
from school import network
from school.network import interfaces,bind,Interface,private_identities
from school.storage import setting,set_value
from household import MOCK,PUBLIC,household
from test_access import device
from school.web import create_app

def wait_until(condition,timeout=5):
    deadline=time.monotonic()+timeout
    while not condition():
        assert time.monotonic()<deadline, 'background network monitor did not settle'
        time.sleep(.025)

def test_windows_profile_is_distinct_from_adapter():
    nic='{WiFi}'
    home=private_identities([(nic,'{House}',1)])
    assert home=={'wifi':'wifi/house'}
    assert home!=private_identities([(nic,'office',1)])
    assert not private_identities([(nic,'house',0)])
    assert not private_identities([(nic,'house',2)])
    assert not private_identities([(nic,'house',1),(nic,'office',1)])
    assert not private_identities([(nic,'',1)])
    # A private WMI category alone cannot enable an unidentified network.
    assert not interfaces([(1,'',1)],[(1,'WLAN','192.168.8.10',24,4)])[0].private

def test_remembered_home_follows_network_without_page_refresh(tmp_path,monkeypatch):
    monkeypatch.setattr(network,'NETWORK_POLL_SECONDS',.08)
    devices=[MOCK]
    away=replace(MOCK,identity='same-adapter/other-private-network')
    with household(tmp_path,devices) as (url,net,_), httpx.Client(base_url=url,trust_env=False,headers={'x-qingtuan':'home'}) as host:
        host.get('/api/gate').raise_for_status()
        host.post('/api/unlock',json={'pin':'test-only','action':'setup'}).raise_for_status()
        target=net.change(MOCK.address,True)
        via=target['url']
        with httpx.Client(base_url=via,trust_env=False,headers={'x-qingtuan':'home'}) as pad:
            pad.get('/api/gate').raise_for_status()
            device=host.get('/api/parent/devices').json()[0]
            host.post('/api/parent/devices',json={'id':device['id'],'allow':True}).raise_for_status()
            pad.post('/api/unlock',json={'pin':'test-only'}).raise_for_status()
            assert pad.get('/api/parent/overview').is_success
            with net.changed:
                devices[:]=[away]
                # Deny the same address on an untrusted network even before the next tick.
                assert pad.get('/api/ping').status_code==403
            wait_until(lambda:net.listener is None)
            assert host.get('/api/parent/overview').is_success and net.remembered
            assert not net.current
            with bind(MOCK.address,net.port):
                devices[:]=[MOCK]
                wait_until(lambda:'重试' in net.warning)
                assert not net.current
            wait_until(lambda:net.current==MOCK)
            assert pad.get('/api/home').is_success
            assert pad.get('/api/parent/overview').status_code==403
            assert net.status()['qr']==target['qr']
            for other in ([],[replace(MOCK,private=False)],[replace(MOCK,address='127.0.0.4')],[replace(MOCK,prefix=24)]):
                devices[:]=other
                wait_until(lambda:net.listener is None)
                assert not net.status()['url'] and net.remembered
                devices[:]=[MOCK]
                wait_until(lambda:net.current==MOCK)
            devices.clear()
            wait_until(lambda:net.listener is None)
            assert not net.change('')['remember']
            devices[:]=[MOCK]
            time.sleep(.2)
            assert not net.status()['url']
    with household(tmp_path,devices) as (_,net,_):
        assert not net.current and not net.remembered

def test_away_at_start_and_discovery_failure(tmp_path,monkeypatch):
    monkeypatch.setattr(network,'NETWORK_POLL_SECONDS',.08)
    with household(tmp_path) as (_,net,_):
        with net.store.connect(True,True) as c:
            set_value(c,'secret','test-only')
            set_value(c,'lan',MOCK.key)
    devices=[replace(MOCK,identity='somewhere-else')]
    with household(tmp_path,devices) as (_,net,_):
        assert net.remembered and not net.current
        devices[:]=[MOCK]
        wait_until(lambda:net.current==MOCK)
        def unavailable():raise OSError('mock offline')
        net.discover=unavailable
        wait_until(lambda:net.listener is None)
        assert net.error and net.remembered
        net.discover=lambda:list(devices)
        wait_until(lambda:net.current==MOCK)
        assert not net.error
        net.change(MOCK.address,False)
        devices.clear()
        wait_until(lambda:net.listener is None)
        devices.append(MOCK)
        assert not net.status()['url'] and not net.remembered
        with net.store.connect(True,True) as c:set_value(c,'lan','a'*64)
    with household(tmp_path,devices) as (_,net,_):
        assert not net.current and '旧设置' in net.status()['error']
        with net.store.connect(True) as c:assert setting(c,'lan')=='a'*64
        net.change(MOCK.address,True)
        assert net.current==MOCK and not net.warning

def test_homes():
    n=interfaces([(3,'home',1),(4,'public',0),(5,'domain',2),(6,'vpn',1)],
      [(3,'WLAN','192.168.8.10',24,4),(4,'pub','192.168.4.2',24,4),
       (5,'work','10.10.2.3',16,4),(6,'tunnel','198.51.100.5',24,4),
       (7,'paused','192.168.0.3',24,4),(3,'unused','172.16.1.4',16,1),
       (3,'broad','10.1.1.5',3,4),(3,'local','127.0.0.2',8,4)])
    assert len(n)==3 and [a.address for a in n if a.private]==['192.168.8.10']
    nic=n[0]
    assert nic.accepts(nic.address,'192.168.8.33')
    for client in ('192.168.9.10','192.168.8.0','192.168.8.255','127.0.0.1','::1','10.0.1.2'):
        assert not nic.accepts(nic.address,client)
    assert not nic.accepts('localhost','192.168.8.6')
    assert not n[1].accepts(n[1].address,n[1].address)
    assert nic.key!=replace(nic,identity='another').key

def test_two_real_listeners(tmp_path):
    devices=[PUBLIC,MOCK]
    h={'x-qingtuan':'home'}
    with household(tmp_path,devices) as (url,net,app), httpx.Client(base_url=url,headers=h,trust_env=False) as host:
        assert not net.current
        assert host.get('api/gate').json()['local']
        assert host.get('api/parent/network').status_code==403
        assert host.post('api/unlock',json={'pin':'test-only','action':'setup'}).is_success
        assert host.post('api/parent/network',json={'address':PUBLIC.address}).status_code==400
        assert host.post('api/parent/network',json={'address':'0.0.0.0'}).status_code==400
        with bind(MOCK.address,net.port):
            assert host.post('api/parent/network',json={'address':MOCK.address}).status_code==409
        assert not net.current
        n=host.post('api/parent/network',json={'address':MOCK.address,'remember':True}).json()
        assert len(n['qr'])>20 and all(set(row)<={'1','0'} for row in n['qr'])
        assert n['url']==f'http://{MOCK.address}:{net.port}/' and n['remember']
        with httpx.Client(base_url=n['url'],headers=h,trust_env=False) as pad:
            assert pad.get('api/gate',headers={'host':'127.0.0.1:'+str(net.port)}).status_code==403
            ticket=pad.get('api/gate').json()
            assert not ticket['local'] and ticket['state']=='pending'
            assert pad.get('api/home').status_code==401
            match=host.get('api/parent/devices').json()[0]
            assert match['pin']==ticket['pin']
            permit={'id':match['id'],'allow':True,'label':'家庭平板'}
            assert host.post('api/parent/devices',json=permit).is_success
            assert pad.get('api/home').is_success
            assert pad.post('api/unlock',json={'pin':'test-only'}).is_success
            assert pad.get('api/parent/overview').is_success
            for path in ('network','devices','backup'):
                assert pad.get('api/parent/'+path).status_code==403
            assert pad.post('api/parent/stop',json={}).status_code==403
            assert not net.quit.is_set()
            assert host.post('api/parent/devices',json=permit|{'allow':False}).is_success
            assert pad.get('api/home').status_code==401
            assert pad.get('api/parent/overview').status_code==401
        devices[1]=replace(MOCK,identity='changed')
        assert not host.get('api/parent/network').json()['address']
        assert net.listener is None
        assert host.get('api/home').is_success
    # Reuse only the previously selected *same* network and private address.
    with household(tmp_path,devices) as (_,net,_):assert not net.current
    with household(tmp_path,[MOCK]) as (_,net,_):
        assert net.current and net.current.address==MOCK.address
        assert net.change('')['address']==''
        assert not net.remembered
    with household(tmp_path,[MOCK]) as (_,net,_):assert not net.current

def test_tab_and_restored_page(tmp_path):
    app=create_app(tmp_path)
    c=device(app)
    tab={'x-qt-tab':'parent-window'}
    assert not c.get('/api/gate').json()['setup']
    assert c.post('/api/unlock',headers=tab,json={'action':'setup','pin':'example-pin'}).is_success
    assert c.get('/api/parent/overview').status_code==403
    assert c.get('/api/parent/overview',headers=tab).is_success
    home=c.get('/api/home').json()
    activity=c.post('/api/study',json={'task':home['tasks'][1]['id']}).json()
    item=activity['questions'][0]
    data=dict(id='stale-page-123',how='try',revision=0,work=item['work'],
              epoch=activity['epoch'],answer=app.state.study.items[item['id']]['answer'])
    backup=c.get('/api/parent/backup',headers=tab).content
    assert c.post('/api/event',json=data).is_success
    assert c.post('/api/parent/restore',headers=tab|{'x-confirm':'restore'},content=backup).is_success
    assert c.post('/api/event',json=data).status_code==410
    assert c.get('/api/home').json()['tasks'][1]['done']==0
    epoch=c.get('/api/gate').json()['epoch']
    assert epoch!=activity['epoch']
    assert c.post('/api/event',json=data|{'epoch':epoch}).is_success
    assert c.get('/api/home').json()['tasks'][1]['done']==1

