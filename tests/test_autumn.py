"""Independent checks for linked answers, audio order, sharing and form scope."""
import json,re
from collections import Counter
from pathlib import Path
import pytest
from fastapi import HTTPException
from test_learning import family
from test_family import submit
from test_language import CONCEPTS

ROOT=Path(__file__).resolve().parents[1]
pack=json.loads((ROOT/'content/courses.json').read_text('utf8'))
items=pack['items']
new=[q for q in items.values() if q.get('track')]
SEP=' ｜ '

def test_balance():
    assert Counter(q['kind'] for q in new)==dict(parts=208,order=32,open=52)
    assert sum(len(q.get('fields',[])) for q in new)==480
    assert Counter(q['lesson'][:2] for q in new)==dict(ca=96,ma=100,ea=96)
    for b,data in pack['rounds'].items():
        assert len(data)==6
        all_ids=[i for t in data.values() if not t['fixed'] for i in t['items']]
        assert len(all_ids)==len(set(all_ids))
        assert set(all_ids)=={q['id'] for q in new if q['lesson'].startswith(b)}
        a,z=[v['items'] for v in data.values() if v['fixed']]
        assert not set(a)&set(z)
        units={items[i]['lesson'][:4] for i in all_ids}
        assert len(units)==(10 if b=='ma' else 8)
        for form in (a,z):
            assert len(form)==len(set(form))==12 and sum('answer' in items[i] for i in form)==10
            assert {items[i]['lesson'][:4] for i in form}==units
            assert {items[i]['track'] for i in form}=={k for k,v in data.items() if not v['fixed']}
    for q in new:
        if q['kind']=='parts':
            assert len(q['answer'].split(SEP))==len(q['fields'])>=2
            for f,v in zip(q['fields'],q['answer'].split(SEP)):
                assert v in f['options'] if f['options'] else v.isdecimal()
                assert set(f)=={'label','options'}
        if q['track']=='talk':assert q['model'] and q['why'] and 'answer' not in q
        if q['track']=='dialog':assert set(q['samples'])=={s for f in q['fields'] for s in f['options']}

def maths(q):
    tag=q['skill']
    text=q['prompt']
    vals=list(map(int,re.findall(r'\d+',text)))
    diagram=q.get('art',{}).get('values')
    if tag=='点阵里的乘法':
        rows,cols=diagram
        return rows,cols,sum([cols]*rows)
    if tag=='比较两种摆法':
        a,b=vals
        return (a+1)*b,a*(b+1)
    if tag=='同一道除法的两种意思':
        a,b,c,d=vals
        assert a%b==c%d==0
        return a//b,c//d,'先是颗数，后是人数'
    if tag=='调整分组':
        n,a,b=vals
        assert n%a==n%b==0
        return n//a,n//b,abs(n//a-n//b)
    if tag=='按形状清点':return 5*vals[0],2*vals[0]
    if tag=='拼图缺块辨认':
        size,n,k=vals
        count=min(n//size,k)
        return n//size,count,n-count*size
    if tag=='把问题补完整':
        a,b,_=vals
        d=int(re.search(r'\d+',q['fields'][2]['label']).group())
        return '层数和每层本数',a*b,a*b//d
    if tag=='口诀和逆运算':
        a,b,c,d=vals
        x,y=map(int,re.findall(r'\d+',q['fields'][2]['label']))
        return b//a,c//d,x//y
    if tag=='转身读方位图':
        start='北东南西'.index(text.split('面向')[1][0])
        return diagram[(start+1)%4],diagram[(start+2)%4]
    if tag=='左右随着人变':
        place=next(i for i,s in enumerate(diagram) if s in text)
        return diagram[place-1],diagram[(place+1)%4]
    if tag=='看算盘再拨一拨':
        n=diagram[0]
        on=(n//10)%5
        add='拨向梁' in text
        assert on<4 if add else on>0
        return n,n+(10 if add else -10)
    if tag=='按线索找三位数':
        mid,= [d for d in range(1,9) if sum(range(d-1,d+2))==vals[0]]
        return mid,str(mid+1)+str(mid)+str(mid-1)
    if tag=='进位错在哪里':
        a,b,bad=vals
        return a%10+b%10,a+b,a+b-bad
    if tag=='退位和验算':
        x,y=vals
        assert x%10<y%10
        return 10+x%10,x-y,f'{x-y} + {y}'
    if tag=='换钱再付款':
        a,b,c,d=vals
        original,paid=10*a+b,10*c+d
        return original,paid,original-paid
    if tag=='小票核对':
        a,b,n,pay=vals
        return a*n,a*n+b,pay-a*n-b
    if tag=='纠正多出来的余数':
        n,k,old,r=vals
        assert n==k*old+r and r>=k
        return r//k,n//k,n%k
    if tag=='循环图案找位置':
        k,n=vals
        cycle=['蓝色']+['黄色']*k+['红色']
        before,offset=divmod(n-1,len(cycle))
        return len(cycle),before,offset+1,cycle[offset]
    if tag=='坐满和坐完':
        k,n=vals
        return n//k,n%k,(n+k-1)//k
    if tag=='反推数量范围':
        k,t=vals
        possible=[n for n in range(100) if n//k==t and n%k]
        return min(possible)%k,max(possible)%k,min(possible),max(possible)
    raise AssertionError(tag)

def test_math_parts():
    tags=Counter()
    for q in new:
        if q['lesson'].startswith('ma') and q['kind']=='parts':
            tags[q['skill']]+=1
            assert SEP.join(map(str,maths(q)))==q['answer'],q['prompt']
    assert len(tags)==20 and set(tags.values())=={4}

def test_dictionary():
    groups={'氵':'海洋泥湖','木':'松杨枝','扌':'提抄','冫':'冰冻','火':'炒','亻':'低伙','纟':'纸线'}
    seen=set()
    for q in new:
        if '部首查字法' not in q['prompt']:continue
        ch=q['prompt'].split('“')[1][0]
        r,=[k for k,v in groups.items() if ch in v]
        glyph=json.loads((ROOT/'client/public/strokes'/f'{ord(ch)}.json').read_text())
        radical_len={'氵':3,'木':4,'扌':3,'冫':2,'火':4,'亻':2,'纟':3}[r]
        assert q['answer']==r+SEP+str(len(glyph['strokes'])-radical_len)
        seen.add(ch)
    assert len(seen)==16

def test_listening():
    vocab={ch:en for row in CONCEPTS.strip().splitlines() for t in row.split('|') for en,ch in [t.rsplit(' ',1)]}
    pairs="""My cousin is short. My aunt is tall.|阿姨 表亲
My uncle is tall. My cousin is short.|叔叔 表亲
She's my cousin. He's my uncle.|表亲 叔叔
He's my uncle. She's my aunt.|叔叔 阿姨
My hamster is small. My dog is big.|狗 仓鼠
My rabbit is big. My cat is small.|兔子 猫
My cousin has a cat. I have a rabbit.|兔子 猫
I have a dog. My cousin has a rabbit.|狗 兔子
It has a long neck. It has a short tail.|脖子 尾巴
It has long ears. It has a short tail.|耳朵 尾巴
The giraffe has a long neck. The bear has a short tail.|熊 长颈鹿
The monkey has a long tail. The giraffe has a long neck.|猴子 长颈鹿
Those are oranges. These are pears.|梨 橙子
These are pumpkins. Those are pears.|南瓜 梨
These are pumpkins. Those are apples.|远处 近处
Those are pumpkins. These are apples.|近处 远处
Have some yogurt. No, thank you. A tart, please.|酸奶 蛋挞
Have a sandwich. No, thank you. Some juice, please.|三明治 果汁
Some juice for my aunt. A sandwich for my dad.|三明治 果汁
A tart for my dad. Some yogurt for my aunt.|蛋挞 酸奶
We sing at school. We draw at school.|唱歌 画画
We read at school. We write at school.|读书 写字
My friend likes to draw. I like to sing.|唱歌 画画
I like to write. My friend likes to read.|写字 读书
Clean the chair, please. Clean the desk, please.|椅子 书桌
Clean the door, please. Clean the window, please.|门 窗户
Clean the desk. Clean the door.|书桌 门
Clean the window. Clean the chair.|窗户 椅子
My mum is a doctor. My dad is a teacher.|教师 医生
My dad is a cook. My mum is a nurse.|厨师 护士
My uncle is a worker. My aunt is a farmer.|农民 工人
My aunt is a teacher. My uncle is a cook.|教师 厨师"""
    answers=dict(l.split('|') for l in pairs.splitlines())
    count=0
    for q in new:
        if q.get('listen'):
            script=q['audio'][0]['text']
            assert q['why'].startswith(script)
            if q['track']=='sequence':
                words=script.rstrip('.').split('. ')
                keys=q['answer'].split(' → ')
                assert 3<=len(words)==len(keys)<=4
                assert set(keys)==set(q['options'])==set(q['pictures'])
                for en,key in zip(words,keys):
                    assert re.search(r'\b'+vocab[key]+r'(?:es|s)?$',en,re.I),(en,key)
                count+=1
            else:assert q['answer']==answers.pop(script).replace(' ',SEP)
    assert count==32 and not answers

def test_shared_and_corrected(family):
    s,_=family
    with s.store.connect(write=True) as c:
        first=s.rounds['ma']['form1']['items'][0]
        key=s.items[first]['lesson']
        idx=s.lessons[key]['stages']['practice'].index(first)
        parent=s.assign(c,s.today(),lesson=key,stage='practice',indices=[idx],amount=1)
        plan=s.study(c,mix='ma',scope='ma01',series='equation')
        q=plan['questions'][0]
        assert q['id']==first
        assert all(z['lesson'].startswith('ma01') for z in plan['questions'])
        assert not any(k in q for k in ('answer','why','revise'))
        for bad in ('3','3 ｜ 5','３ ｜ 5 ｜ 15','3 ｜ x ｜ 15'):
            with pytest.raises(HTTPException):submit(s,c,q,bad)
        w=submit(s,c,q,'3 ｜ 6 ｜ 15')
        assert w['revise']==[1] and w['level']==1 and 'answer' not in w
        saved=s.study(c,mix='ma',series='form1')['questions'][0]
        assert saved==w
        fixed=submit(s,c,w,'03 ｜ 05 ｜ 15')
        assert fixed['result']=='helped'
        assert s.study(c,task=parent['id'])['questions'][0]['work']==q['work']
        assert s.home(c)['roundResults'][first]=='helped'
        assert s.home(c)['stats']['done']==1
        s.set_position(c,'e',s.bycode['ea0401'])
        listen=s.study(c,mix='ea',scope='class',series='listen',limit=15)
        assert {q['lesson'][:4] for q in listen['questions']}=={'ea01','ea02','ea03','ea04'}
        for q in listen['questions']:
            assert all(set(a)=={'src','lang'} for a in q['audio'])
            assert not set(q).intersection(('answer','hints','why','samples'))
        for kw in (dict(mix='cb',series='sounds'),dict(mix='ca',series='form1',scope='class'),
                   dict(mix='ma',series='dialog'),dict(mix='ea',series='sequence',mode='deep')):
            with pytest.raises(HTTPException):s.study(c,**kw)
