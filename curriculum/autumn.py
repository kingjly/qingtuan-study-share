"""Practice sets for the autumn books. See docs/苏州二上资料与题型.md for source checks."""
from .core import digest,action,clip

SEP=' ｜ '

def choice(label,answer,*other):
    return (label,str(answer),[str(answer),*map(str,other)])

def num(label,n):
    return (label,str(n),[])

def parts(track,skill,prompt,fields,h1,h2,why,*,challenge=True,**kw):
    # Keep keys out of the field objects passed to the child, and discard author order.
    group=[]
    for i,(label,key,pool) in enumerate(fields):
        assert key and (not pool and key.isascii() and key.isdigit() or
                        len(set(pool))==len(pool)>=2 and key in pool), (label,key,pool)
        assert all(SEP not in s for s in pool)
        group.append(dict(label=label,options=sorted(pool,key=lambda v:digest(skill,prompt,kw.get('body'),kw.get('audio'),i,v))))
    return dict(kind='parts',track=track,challenge=challenge,skill=skill,prompt=prompt,fields=group,
                answer=SEP.join(k for _,k,_ in fields),hints=[h1,h2],why=why,**kw)

def oral(skill,title,body,checks,example,**kw):
    return action(skill,title,body,checks,track='talk',model=example,**kw)

TRACKS={
 'ca':{'sounds':('字音和字形','读准多音字，分清形近字'), 'sentence':('词句和标点','放进句子，再检查两处空格'),
       'evidence':('阅读找依据','读一段新故事，找出支持答案的细节'),'talk':('背诵和表达','背一背，说清经过和想法')},
 'ma':{'equation':('看图和列式','看清每一份，想清为什么这样算'), 'logic':('推算和验算','算出结果，再倒过来检查'),
       'use':('方向和应用','读懂条件，解决购物和分配问题'),'talk':('动手讲数学','摆一摆、指一指，把理由讲出来')},
 'ea':{'sequence':('听音排图','记住先后，按顺序点图片'), 'listen':('听懂两条线索','听清是谁、是什么、做什么'),
       'dialog':('问句找答语','看清场景，给对话选好下句'),'talk':('家庭小对话','和家人分角色说一说')},
}

# Every form has ten scored tasks on different skills and two family activities.
# With two forms per book the child can try transfer without repeating an item.
FORMS={
 'ca':('01sounds','02sentence','03sounds','04evidence','04talk','05sentence',
       '06sounds','07sentence','08evidence','02evidence','08sentence','08talk'),
 'ma':('01equation','02equation','03logic','04equation','05use','05talk',
       '06logic','07logic','08use','09logic','10use','09talk'),
 'ea':('01dialog','02sequence','03listen','04listen','04talk','06dialog',
       '07sequence','08listen','09dialog','04sequence','08dialog','09talk')
}

def build(lib):
    from . import autumn_english,autumn_math,autumn_chinese
    for module in (autumn_english,autumn_math,autumn_chinese):
        for code,items in module.build().items():
            lib.extra.setdefault(code,[]).extend(items)

def rounds(lib):
    result={}
    for book,tracks in TRACKS.items():
        pool=[q for q in lib.items.values() if q['lesson'].startswith(book) and q.get('track')]
        if not pool:continue
        book_rounds=result[book]={}
        for key,(label,descr) in tracks.items():
            ids=[v['id'] for v in pool if v['track']==key]
            assert ids,(book,key)
            book_rounds[key]=dict(title=label,desc=descr,items=ids,fixed=False)
        for n in [0,1]:
            ids=[]
            for selector in FORMS[book]:
                group=[v for v in pool if v['lesson'][2:4]+v['track']==selector]
                assert len(group)>=2,(book,selector)
                # The second form uses another prompt and, where possible, another skill.
                chosen=group[0] if n==0 else next((q for q in reversed(group) if q['skill']!=group[0]['skill']),group[-1])
                ids.append(chosen['id'])
            assert len(ids)==len(set(ids))==12
            label='甲' if n==0 else '乙'
            book_rounds['form'+str(n+1)]=dict(title='期末闯关 · '+label+'组',desc='10 道综合练习 + 2 项家庭口头活动',items=ids,fixed=True)
        assert set(book_rounds['form1']['items']).isdisjoint(book_rounds['form2']['items'])
    return result

