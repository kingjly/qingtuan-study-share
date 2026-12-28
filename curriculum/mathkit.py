"""Small, reproducible problem families. Every solved example uses its own operands."""
from .core import art,quiz,action

CN='零一二三四五六七八九'
def cn(n):
    if n<10:return CN[n]
    if n<20:return '十'+(CN[n%10] if n%10 else '')
    if n<100:return CN[n//10]+'十'+(CN[n%10] if n%10 else '')
    raise ValueError(n)
def chant(x,y):
    a,b=sorted([x,y])
    return CN[a]+CN[b]+('得' if x*y<10 else '')+cn(x*y)
def numeric(skill,prompt,answer,hint,demo,why,*,unit='',**kw):
    assert 0<=answer<100000,(skill,prompt)
    return dict(kind='number',skill=skill,prompt=prompt,answer=str(answer),hints=[hint,demo],why=why,unit=unit,**kw)
def choose(skill,prompt,n,others,hint,demo,why,formatter=str,**kw):
    pool=list(dict.fromkeys([formatter(k) for k in others if k!=n and k>=0]))
    right=formatter(n)
    wrong=[v for v in pool if v!=right]
    assert len(wrong)>=2,(n,others,wrong)
    return quiz(skill,prompt,right,wrong[:2],hint,demo,why,**kw)
def register(lib,table,factory):
    """First five items are the parent-assignable default. Later items are practice or transfer."""
    for row in table.strip().splitlines():
        if not row.strip():continue
        name,topic,kinds,idea,propose,check=row.split('|')
        code,title=name.split(' ',1)
        seed=int(code[2:])
        families=kinds.split()
        def item(f,i):return factory(f,i,seed)
        pattern=[families[i%len(families)] for i in range(5)]
        counts={}
        batches=[]
        for block in range(2):
            batch=[]
            for mode in pattern:
                i=counts.get(mode,0)
                batch.append(item(mode,i))
                counts[mode]=i+1
            batches.append(batch)
        extras=[]
        for mode in dict.fromkeys(pattern):
            for x in range(2):
                extras.append(item(mode,counts[mode]+x))
        review,practice=batches
        board=art('tangram') if code.startswith('ma03') else None
        if code.startswith("mb04"):board=art("clockwork",7,0)
        open_task=action("动手与表达",topic+" · 动手试试",propose,check,**({'art':board} if board else {}))
        hands=code[:4] in ('ma03','ma05','ma08','mb02','mb04','mb08') or code in ('ma1003','mb1105')
        start=action("预习发现","先想一想，再翻开课本",idea+"\n翻到《"+title+"》，找出一道和它有关的图或例子。",f"用自己的话说出“{topic}”要解决的问题。不明白的地方，可以记下来带到课堂上。")
        # A worked example is part of preview, so it has its own id and figures.
        example=extras.pop(0)
        if hands:
            review.append(open_task)
            extension=action("拓展挑战","给家人出一道题",propose+"\n换一个摆法或条件，请家人试着完成。你来讲明白哪里变了。",check+"再听一听家人的办法和你的有什么不同。",**({'art':board} if board else {}))
        else:extension=open_task
        lib.add(code,title,topic,idea,preview=[start,example],review=review,practice=practice,extend=[extension],variants=extras)

def fact(mode,i,seed):
    symbol,_,digits=mode.partition(':')
    cap=int(digits or 6)
    base=cap if digits and symbol not in ('small','mixed','mixeddiv','array','repeat','expr','equal','share','per','prod','story','groups') else 0
    k=i+seed
    if not base:
        a,b=2+(seed+i)%(cap-1),2+(seed//3+2*i+i//(cap-1))%(cap-1)
    else:
        a,b=1+(seed-i)%cap,base
    if symbol=="small":
        a,b=1+(i+seed)%4,1+(i//4+seed)%4
    if symbol not in ('small','mixed','mixeddiv','facts','divide','missing','mixedop'):
        pairs=[(x,y) for x in range(2,6) for y in range(2,6) if x!=y]
        a,b=pairs[(seed+i*5)%len(pairs)]
    n=a*b
    times=chant(a,b)
    hint=f"先想 {a} 个 {b} 是多少。"
    add=' + '.join([str(b)]*a)
    step=f"每行 {b} 个，数 {a} 行。把它们连起来就是 {add}。"
    product=f"{a} × {b} = {n}。乘法口诀是“{times}”。"
    groups=art('array',a,b)
    if symbol=='array':
        return quiz("认识几个几","小圆片每行一样多。照着图按行数，哪一句说得对？",f'{a} 个 {b}',[f'{b} 个 {a}',f'{a} 个 {b+1}'],
             "先数一行有几个，再数一共有几行。",step,f"每行 {b} 个，有 {a} 行，就是 {a} 个 {b}。",art=groups)
    if symbol=='repeat':
        return numeric("相同加数连加",f"{a} 只碗里，每碗放 {b} 颗豆。一共多少颗？",n,
             "每只碗里的数量相同，用连加试一试。",step,f"把 {b} 连加 {a} 次，{add} = {n}。",unit="颗",hintArt=groups)
    if symbol=='expr':
        return quiz("乘法的含义",f"算式 {add} 可以写成哪个乘法算式？",f'{a} × {b}',[f'{a} + {b}',f'{a+1} × {b}'],
             "有几个相同的加数？",step,f"{add} 表示 {a} 个 {b} 相加，可以写成 {a} × {b}，也可以写成 {b} × {a}。",hintArt=groups)
    if symbol in ('facts','small','mixed'):
        ask=f"{a} × {b} = ？" if not base or i<cap else f"有 {a} 盒蜡笔，每盒 {b} 支。共有几支？"
        return numeric((digits+' 的乘法口诀' if symbol=='facts' else "用口诀算乘法"),ask,n,hint,
               f"从 {b} 开始，每次增加 {b}，数到第 {a} 次。",product,hintArt=groups)
    if symbol=='missing':
        ask=f"□ × {b} = {n}，方框里填几？" if i<cap else f"{b} × □ = {n}，想口诀补出空格里的数。"
        return numeric("补全乘法算式",ask,a,
             f"找一句里边有 {b}，结果是 {n} 的口诀。",f"把 {n} 个点每 {b} 个圈起来，数一数有几组。",f"{times}，所以方框里填 {a}。",hintArt=groups)
    if symbol=='equal':
        return quiz("平均分",f"把 {n} 颗糖放进 {a} 个盘子，怎样放才是平均分？",f'每盘都放 {b} 颗',
            [f'第一盘放 {b+1} 颗，第二盘放 {b-1} 颗',f'第一盘放 {n} 颗，其余盘子空着'],
            "平均分的时候，每份要同样多。","试着每个盘子先发一颗，一轮一轮地发。",f"每盘 {b} 颗，{a} 盘一样多，合起来正好是 {n} 颗。",hintArt=groups)
    if symbol in ('divide','mixeddiv'):
        ask=f"{n} ÷ {b} = ？" if (i<cap and not (i%4==3 and cap==9)) or not base else f"{n} 个松果平均装进 {b} 个袋子，每袋装几个？"
        return numeric((digits+' 的口诀求商' if symbol=='divide' else '用口诀求商'),ask,a,
              f"想一想，几乘 {b} 等于 {n}？",f"每 {b} 个点看成一组，数一数有几组。",
              f"因为{times}，所以 {n} ÷ {b} = {a}。",hintArt=groups)
    if symbol=='share':
        return numeric("平均分成几份",f"{n} 颗草莓平均分给 {a} 人，每人分几颗？",b,
               "每个人一样多，分完正好用完。",f"每一行代表一个人。摆成 {a} 行，看看一行有几颗。",
               f"{n} ÷ {a} = {b}（颗）。每人 {b} 颗，{a} 人正好分完。",unit='颗',hintArt=groups)
    if symbol=='per':
        return numeric("按每份的数量分",f"{n} 枝画笔，每 {b} 枝装一筒，需要多少筒？",a,
               "每装一筒，手里的画笔就减少一份。",f"每 {b} 枝排一行，看看能排几行。",
               f"{n} ÷ {b} = {a}（筒）。{a} 筒，每筒 {b} 枝，正好 {n} 枝。",unit="筒",hintArt=groups)
    if symbol=='mixedop':
        c=2+i%3
        return numeric("乘除连算",f"{n} ÷ {b} × {c} = ？",a*c,
              "只有乘法和除法，按从左到右的顺序算。",f"先算 {n} ÷ {b} = {a}，再用这个结果乘 {c}。",
              f"{n} ÷ {b} = {a}，{a} × {c} = {a*c}。")
    if symbol=='groups':
        return quiz("选择除法算式",f"{n} 张卡片，平均放进 {a} 个信封。求每个信封有几张，用哪个算式？",f'{n} ÷ {a}',
              [f'{n} × {a}',f'{n} + {a}'],"总数知道了，每个信封要一样多。",
              f"把 {n} 张摆成 {a} 排。看看一排有几张。",f"总数除以份数，{n} ÷ {a} = {b}（张）。",hintArt=groups)
    if symbol in ('prod','story'):
        item,bag,measure=[("小船","排","只"),("图书","层","本"),("小花","束","朵"),("铅笔","盒","支")][k%4]
        return numeric("求相同几份的总数",f"{a} {bag}{item}，每{bag}有 {b} {measure}。一共有多少{measure}{item}？",n,hint,step,
               f"求 {a} 个 {b} 的和，{a} × {b} = {n}（{measure}）。",unit=measure,hintArt=groups)
    raise ValueError(mode)

