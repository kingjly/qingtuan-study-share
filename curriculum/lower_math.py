"""苏教版二下。长度、时间、倍数、分类、四位数和图形均使用独立的题目族。"""
from pathlib import Path
from .core import quiz,art
from .mathkit import register,choose,numeric,CN
from .upper_math import remainder

def measurement(mode,i,seed):
    k=seed+i
    if mode=='segment':
        n=2+k%8
        return numeric("用同样的单位量","彩带和下面几个同样长的小格一样长？",n,
            "沿着彩带看，起点和终点在哪里？","从彩带左端起，每一格是一份。数格子，不数分界线。",
            f"从头到尾正好有 {n} 格。每格一样长，中间没有空隙。",unit="格",art=art('segments',n))
    if mode=='howmeasure':
        thing=['小书签','长纸条','彩带','练习本的长边','铅笔','纸盒的一条边'][(k//2)%6]
        if k%2:
            return quiz("测量的方法",f"用相同的小纸片量{thing}，哪种摆法合适？","从一端起，一片紧接一片",
              ["每两片重叠一点","每两片之间空一格"],"纸片之间会不会有地方没量到，或被量了两次？",
              "两片纸的边要正好贴在一起，起点也要对齐。","从一端开始不重不漏地排到另一端，才能用小纸片的数量表示长度。")
        return quiz("测量的方法",f"两个人用纸片量同一件东西（{thing}）。想直接比较用了几片，要先约定什么？",
          "每片纸的长度相同",["纸片上画同样的花","两个人用不同长度的纸片"],"一片纸表示多长？",
          "同一条边，纸片越长，用的片数越少。","只有每片一样长，又都摆得不重不漏，片数才可以直接比较。")
    if mode=='units':
        obj,n,unit=[('一支铅笔的长度',16,'厘米'),('一间教室的长度',8,'米'),('一本练习本的宽',18,'厘米'),
            ('一扇教室门的高度',2,'米'),('一块橡皮的长度',4,'厘米'),('一辆大巴车的长度',10,'米'),
            ('一根筷子的长度',25,'厘米'),('一张双人床的长度',2,'米')][k%8]
        return quiz("选择长度单位",f"{obj}大约是 {n}（　）。哪种单位最合适？",unit,
            [s for s in ['厘米','米','分钟'] if s!=unit],
            "想一想这种物品是比较长还是比较短。","直尺上从 0 到 1 的大格是 1 厘米，100 厘米才有 1 米。",
            f"按日常大小，{obj}用 {n} {unit}表示更合适。分钟用来量时间。")
    if mode in ('ruler','shift'):
        left=0 if mode=='ruler' else 1+k%4
        length=2+k%8 if not left else 2+(i*3+seed)%7
        right=left+length
        return numeric("读直尺上的长度","沿着尺子看，蓝色纸条长多少厘米？",length,
           "先看左端和哪条刻度线对齐，再看右端。","数纸条跨过的格子。也可以用右端的数减去左端的数。",
           f"左端对准 {left}，右端对准 {right}。{right} − {left} = {length}（厘米）。图上的尺只用来读刻度。",unit="厘米",art=art('ruler',left,right))
    if mode=='meter':
        n=1+k%9
        return numeric("米和厘米",f"{n} 米是多少厘米？",n*100,
          "把 1 米看成 1 个百厘米。","每多 1 米就多 100 厘米。可以一百一百地数。",
          f"{n} 米里有 {n} 个 100 厘米，所以是 {n*100} 厘米。",unit="厘米")
    if mode=='convert':
        m=1+k%3
        cm=11+(i*13+seed)%77
        return numeric("米和厘米",f"一条绳长 {m} 米 {cm} 厘米。一共多少厘米？",m*100+cm,
              "要把米也换成厘米。",f"1 米有 100 厘米，{m} 米有 {m*100} 厘米。",
              f"{m*100} + {cm} = {m*100+cm}（厘米）。",unit='厘米')
    if mode in ('decimal','readmeters','smallcm'):
        m=(k%3)+1
        cm=1+(i*3+seed)%8 if mode=='smallcm' else (1+(k*5)%8)*10+1+(i+seed)%8
        n=m*100+cm
        value=f"{m}.{cm:02d}"
        why=f"{value} 米表示 {m} 米 {cm} 厘米，也就是 {n} 厘米。"
        hint="小数点左边是几米，右边两位合起来表示几厘米。"
        demo="先看一个例子。1.06 米就是 1 米 6 厘米，1.60 米是 1 米 60 厘米。"
        if mode=='readmeters':
            return numeric("小数表示长度",f"{value} 米是 {m} 米和多少厘米？",cm,hint,demo,why,unit="厘米")
        if mode=='smallcm':
            return numeric("小数表示长度",f"彩带长 {value} 米，合起来是多少厘米？",n,hint,demo,why,unit="厘米")
        return choose("小数表示长度",f"{m} 米 {cm} 厘米，选出一样长的。",n,
                [m*100+cm%10,n+100,n-10],hint,demo,why,lambda x:f"{x//100}.{x%100:02d} 米")
    if mode=='bodypart':
        parts=[
         ('桌面的长边','一拃','一根头发的粗细','一小步的时间','张开手掌，可以在桌边一拃一拃地量。'),
         ('房间的长度','一步的长度','一根睫毛的长度','一分钟','在地面上一步接一步，能较快地估计房间长。'),
         ('一个小纽扣的宽','手指的宽度','从肩膀到脚的长度','一小时','小物件适合用短一些的身体尺。'),
         ('一本书的高度','一拃','十步的长度','体重','用手掌比一比，就能大致知道书的高度。'),
         ('走廊的长度','一步的长度','指甲的厚度','一个下午','走廊很长，通常可以用脚步估一估。'),
         ('笔帽的宽度','手指的宽度','一步的长度','走一步用的时间','笔帽窄，用手指宽度来比较方便。')]
        thing,a,b,c,w=parts[k%6]
        return quiz("选择身体尺",f"想估一估{thing}，用哪一种身体尺比较方便？",a,[b,c],"先想一想要量的是长还是短。",
           "量长一些的东西可以用步长，短一些的可以用手掌或手指，还要考虑量起来方便不方便。",w)
    if mode in ('bodycount','span'):
        length=12+k%6
        n=2+(seed//3+3*i+i//3)%4
        total=n*length
        if mode=='span':
            return numeric("用身体尺估测",f"小青一拃约 {length} 厘米。量 {total} 厘米长的桌边，大约需要几拃？",n,
              "从一端开始一拃一拃地量。",f"从 {length} 起，每次再数 {length}，到 {total} 时停下。",
              f"{' + '.join([str(length)]*n)} = {total}，一共是 {n} 拃。",unit="拃")
        return numeric("用身体尺估测",f"小青的一拃大约是 {length} 厘米。纸条正好有 {n} 拃，大约长多少厘米？",total,
          "一拃、一拃地把长度加起来。",f"每一小段算 {length} 厘米。先算两段，再看看还要加几段。",
          f"{' + '.join([str(length)]*n)} = {total}（厘米）。一拃只是估计，所以结果也是大约的长度。",unit="厘米",hintArt=art('segments',n))
    raise ValueError(mode)

def multiples(mode,i,seed):
    a=2+(i+seed)%5
    b=2+(seed//4+i*2+i//5)%5
    n=a*b
    picture=art('ratio',a,b)
    hint=f"先把 {a} 个看成一份。"
    step=f"数一数，{n} 里面有几个 {a}。每次圈出 {a} 个，圈完正好用完。"
    why=f"{n} ÷ {a} = {b}。{n} 里面有 {b} 个 {a}，所以 {n} 是 {a} 的 {b} 倍。"
    if mode=="ratio":
        return numeric("认识倍数","蓝点的个数是红点的几倍？",b,hint,step,why,art=picture,unit="倍")
    if mode=="groupspair":
        return quiz("认识倍数",f"红点 {a} 个，蓝点 {n} 个。哪句话是对的？",f"蓝点是红点的 {b} 倍",
          [f"蓝点是红点的 {b+1} 倍",f"红点是蓝点的 {b} 倍"],hint,step,why,hintArt=picture)
    pair=[('小船','只'),('贴纸','张'),('故事书','本'),('铅笔','支')][(seed+i)%4]
    obj,unit=pair
    if mode=="timesword":
        return numeric("求一个数的几倍",f"小青有 {a} {unit}{obj}，小禾有小青的 {b} 倍。小禾有多少{unit}{obj}？",n,
         hint,f"小禾有 {b} 份相同的数量，每份有 {a} {unit}。",f"{a} × {b} = {n}（{unit}）。求 {b} 个 {a} 的和用乘法。",unit=unit,hintArt=picture)
    if mode=="timeseq":
        return quiz("求一个数的几倍",f"要求 {a} 的 {b} 倍是多少，选哪一个算式？",f"{a} × {b}",[f"{a} × {b+1}",f"{a} × {b-1}"],
           hint,f"把 {a} 连续相加 {b} 次，想想乘法的含义。",f"{a} 的 {b} 倍就是 {b} 个 {a}，{a} × {b} = {n}。",hintArt=picture)
    return numeric("求一个数是另一个数的几倍",f"小青有 {a} {unit}{obj}，小禾有 {n} {unit}。小禾的{obj}数量是小青的几倍？",
        b,hint,step,why,unit="倍",hintArt=picture)

def moment(t):
    h=(t//60-1)%12+1
    return f"{h} 时"+(f" {t%60} 分" if t%60 else "整")
def electronic(t):
    return f"{(t//60-1)%12+1}:{t%60:02d}"

def time_tasks(mode,i,seed):
    k=i+seed
    h=1+k%12
    m=[0,30,10,45,15,5,55,25][i%8] if mode=='clock' else (k*7)%59
    if mode=="digital":m=[3,20,7,48,5,30,50,18][i%8]
    t=h*60+m
    clock=art("clock",h,m)
    if mode in ('clock','digital','minuteclock'):
        hint="短针是时针，长针是分针。先找时针刚刚走过的数。"
        step="从 12 开始数分针走了几格。每大格 5 分，每小格 1 分。"
        why=f"分针从 12 走了 {m} 小格，时针"+(f"刚好指着 {h}" if not m else f"走过了 {h}，还没到 {h%12+1}")+f"。现在是 {moment(t)}，也可以写成 {electronic(t)}。"
        if mode=='minuteclock':
            return numeric("看分针","分针表示的是几分？",m,"看蓝色长针，从 12 开始数小格。",step,
                f"从 12 顺时针数到长针，{m//5} 个大格再加 {m%5} 个小格，共 {m} 分。",art=clock,unit="分")
        if mode=='digital':
            return choose("电子钟和指针钟","哪一个电子钟时间与图中的时刻相同？",t,[t+60,t+10],hint,step,why,
                    electronic,art=clock)
        return choose("认识钟面时间","图上是几时几分？",t,[t+60,t+(5 if m else 30)],hint,step,why,moment,art=clock)
    if mode=='secondhand':
        secs=1+(k*7)%59
        return numeric("认识秒针","细红针从 12 开始走，不到一圈。已经走了几秒？",secs,
          "最长的细红针是秒针。","秒针每走一小格是 1 秒。先数完整的大格，每大格 5 秒。",
          f"走过 {secs//5} 个完整大格，又走 {secs%5} 小格，一共 {secs} 秒。",unit="秒",art=art("clock",h,0,secs))
    if mode=='seconds':
        n=5+k%11*4
        return numeric("分和秒的换算",f"小青拍球已经拍了 {n} 秒，还要拍多少秒才满 1 分钟？",60-n,
          "1 分钟，秒针正好走满一圈。","1 分钟是 60 秒，用全部的秒数减去已经过去的。",
          f"60 − {n} = {60-n}（秒）。再过 {60-n} 秒，正好 1 分钟。",unit="秒",hintArt=art("clock",h,0,n))
    if mode=='timeunit':
        activity,n,unit=[('说一个短词大约用',1,'秒'),('小学生上一节课大约用',40,'分'),
          ('读一个短句大约用',4,'秒'),('夜里睡觉大约用',10,'小时'),('做一遍眼保健操大约用',5,'分'),
          ('一首普通儿歌大约播放',2,'分')][k%6]
        return quiz("选择时间单位",f"{activity} {n}（　）。哪一个最合适？",unit,
             [v for v in ['小时','分','秒'] if v!=unit],"先想一想做这件事的时间长还是短。",
             "拍一下手很快，吃一顿饭通常需要许多分钟，夜里睡觉常常用好几个小时。",
             f"按日常情况，{activity} {n} {unit}比较合适。1 小时等于 60 分，1 分等于 60 秒。")
    if mode=='tick':
        n=1+k%10
        return numeric("钟表上的一圈",f"分针从 12 开始，走了 {n} 个大格，一共过去多少分？",n*5,
             "分针绕一圈是 60 分钟。","相邻的两个数字之间有 5 个小格，分针走过就是 5 分。",
             f"每大格 5 分，走 {n} 个大格就是 {n} × 5 = {n*5}（分）。",unit='分',hintArt=art("clock",h,n*5))
    duration=[15,20,35,25,40,30,10,45][i%8]
    hour=7+(k%4)
    m=5*(i*3+seed)%60
    t=hour*60+m
    end=t+duration
    event=['阅读','画画','搭积木','拼图'][k%4]
    if m+duration>=60:
        step=f"先到 {hour+1} 时整，要用 {60-m} 分。再往后数。"
        calc=f"从 {electronic(t)} 到 {hour+1} 时整过了 {60-m} 分，再过 {end%60} 分，一共 {duration} 分。"
    else:
        step="两个时刻在同一个小时里，数一数分针走过的格子。"
        calc=f"{end%60} − {m} = {duration}（分）。"
    if mode=='elapsed':
        return numeric("计算经过的时间",f"{electronic(t)} 开始{event}，{electronic(end)} 结束。用了多少分？",duration,
           "结束和开始之间隔了几分钟？注意有没有经过下一个整点。",step,calc,unit='分',
           art=art('twoclocks',hour,m,(end//60-1)%12+1,end%60))
    return choose("推算结束时刻",f"{electronic(t)} 开始{event}，过 {duration} 分钟结束。结束时是几点？",end,
        [end+5,end-5],"从开始的时刻往后数，不是往前数。",step,
        f"{calc}从 {electronic(t)} 往后数 {duration} 分，正好到 {electronic(end)}。",electronic,hintArt=art("clock",hour,m))

# Each digit of the two-digit factor times the single-digit multiplier stays within nine.
def two_digit(mode,i,seed):
    triples=[(a,b,d) for d in range(2,5) for a in range(1,10//d+1) for b in range(0,5) if a*d<10 and b*d<10]
    a,b,d=triples[(seed+7*i)%len(triples)]
    number=a*10+b
    result=number*d
    obj,unit=[('卡片','张'),('跳绳','根'),('贴纸','张'),('小棒','根')][(seed+i)%4]
    if mode in ('multiply','multstory'):
        prompt=f"{number} × {d} = ？" if mode=='multiply' else f"每盒有 {number} {unit}{obj}。{d} 盒一共有多少{unit}？"
        if b==0:return numeric("两位数乘一位数",prompt,result,"把整十数看成几个十。",f"先算 {a} × {d}，再想得到的是几个十。",f"{a} 个十乘 {d} 就是 {a*d} 个十，结果是 {result}。",unit=unit if mode=='multstory' else '',hintArt=art('digits',str(number)))
        step=f"先算 {a*10} × {d} = {a*d*10}，再算 {b} × {d}。"
        why=f"{step}个位得到 {b*d}，合起来 {a*d*10} + {b*d} = {result}。"
        return numeric("两位数乘一位数",prompt,result,"把两位数拆成整十数和个位上的数，分别去乘。",step,
          why,unit=unit if mode=='multstory' else '',hintArt=art('split',number,d,'×'))
    if mode=='inverse':
        return quiz("乘除互相检查",f"想用除法检查 {number} × {d} = {result}，可以怎样列式？",f"{result} ÷ {d} = {number}",
         [f"{result} ÷ {d} = {number+1}",f"{result} ÷ {number} = {d+1}"],"用乘积除以其中一个乘数。","如果原来的乘法正确，除出来的商应该是另一个乘数。",
         f"用 {result} 除以 {d}，结果是 {number}，和原来的乘数相同。")
    prompt=f"{result} ÷ {d} = ？" if mode=='divide2' else f"把 {result} {unit}{obj}平均分给 {d} 人，每人得到多少{unit}？"
    if b==0:return numeric("两位数除以一位数",prompt,number,"把整十数看成几个十。",f"先想 {a*d} 个十平均分成 {d} 份，每份有几个十。",f"{a*d} ÷ {d} = {a}，每份有 {a} 个十，也就是 {number}。",unit=unit if mode=='divstory' else '',hintArt=art('digits',str(result)))
    step=f"先分 {a*d} 个十，每份得到 {a} 个十。再分 {b*d} 个一。"
    why=f"{a*d*10} ÷ {d} = {a*10}，{b*d} ÷ {d} = {b}。{a*10} + {b} = {number}。"
    return numeric("两位数除以一位数",prompt,number,"整十数和剩下的几个一要分成同样多的份。",step,
        why,unit=unit if mode=='divstory' else '',hintArt=art('split',result,d,'÷'))

def statistics(mode,i,seed):
    k=seed+i
    if mode in ("sorttwo","sortshape","sortcolor"):
        # Each code is colour followed by shape. Non-colour labels are always provided.
        color=k%2
        shape=(i//2+seed)%3
        target=color*3+shape
        cards=list(range(6))+[target]*(1+i%3)+[(target+2)%6,(target+3)%6]
        import random
        random.Random(k).shuffle(cards)
        colors=['红色','蓝色']
        shapes=['圆形','三角形','正方形']
        picture=art("tokens",*cards)
        if mode=="sorttwo":
            n=cards.count(target)
            name=colors[color]+shapes[shape]
            return numeric("逐层分类",f"图中有几个{name}？",n,
             f"先只看{colors[color]}的图形。",f"再从{colors[color]}图形里面挑出{shapes[shape]}，每找到一个就点一下。",
             f"一共有 {sum(c//3==color for c in cards)} 个{colors[color]}图形，其中 {n} 个是{shapes[shape]}。",art=picture,unit="个")
        by_color=mode=='sortcolor'
        name=colors[color]+'图形' if by_color else shapes[shape]
        n=sum(c//3==color if by_color else c%3==shape for c in cards)
        return numeric("按一个标准分类",f"一共有几个{name}？",n,
            "这次只看颜色，不用管形状。" if by_color else "这次只看形状，不用管颜色。",
            "从左到右，每找到一个符合要求的图形，就点一下做个记号。",
            f"在 {len(cards)} 个图形中，有 {n} 个{name}。换一种分类方法，总个数还是 {len(cards)} 个。",unit="个",art=picture)
    vote=[2+k%4,6+(seed+i*2)%4,1+(i+seed//2)%5]
    r=k%3
    votes=vote[r:]+vote[:r]
    names=['画画','唱歌','跳绳']
    target=(i//2+seed)%3
    display=art('chart',*votes)
    if mode=='vote':
        n=votes[target]
        return numeric("看图统计",f"每人选一项。选{names[target]}的有多少人？",n,
          "找对应的那一行。","一个小方格表示一个人，数完一格再数下一格。",
          f"{names[target]}那一行涂了 {n} 格，表示有 {n} 人。",unit="人",art=display)
    if mode=='totalvote':
        return numeric("核对人数","每人只选一项，有多少人参加了这次调查？",sum(votes),
           "每一行的人都要算。","先数出三行各有几个涂色格，再把三个数相加。",
           f"{votes[0]} + {votes[1]} + {votes[2]} = {sum(votes)}（人）。没有重复投票，所以总票数就是总人数。",unit="人",art=display)
    if mode=='votemore':
        a=votes.index(max(votes))
        b=(a+i%2+1)%3
        return numeric("比较两类数据",f"选{names[a]}的比选{names[b]}的多几人？",votes[a]-votes[b],
             "找到要比较的两行，左边对齐。","从多的一行里去掉和另一行同样多的部分，数一数还多几格。",
             f"{votes[a]} − {votes[b]} = {votes[a]-votes[b]}（人）。多出来的格子就是相差的人数。",unit="人",art=display)
    n=5+k%12
    return numeric("用正字记录","每一笔代表一票，画完一个“正”字有 5 票。图里共记了几票？",n,
        "先数完整的“正”字，再数零散的笔画。",f"完整的“正”字有 {n//5} 个。先用 5 乘完整的个数。",
        f"{n//5} 个“正”记了 {n//5*5} 票，另外有 {n%5} 票。一共 {n} 票。",unit="票",art=art('tallies',n))

def four_text(n):
    out=''
    gap=False
    for d,p in zip(str(n),'千百十 '):
        if d=='0':
            gap=True
        else:
            if gap and out:out+='零'
            out+=CN[int(d)]+p.strip()
            gap=False
    return out

def magnitude(mode,i,seed):
    k=seed+i
    if mode in ('thousand','near1000'):
        n=1+k%9
        if mode=='thousand':
            return numeric("认识一千",f"已经有 {n} 个百，还要几个百才能组成 1000？",10-n,
             "一千里面有几个百？","一格表示一百，把 10 个格子都填满就是一千。看看还空着几格。",f"10 个百组成一千。10 − {n} = {10-n}，还要 {10-n} 个百。",unit="个百",hintArt=art('hundreds',n,10))
        return numeric("数到一千",f"从 {1000-n} 起，再往后数几个一就是 1000？",n,
          "从下一个数开始数。","999 后面的数是 1000，数一数还需要走几步。",
          f"{1000-n} 加上 {n} 就是 1000，所以还要 {n} 个一。",unit='个一',hintArt=art('line',1000-n,1000))
    a,b,d,e=1+k%8,1+(k//3+i)%8,1+(seed+3*i)%8,1+(seed//7+i)%8
    if mode in ('make4','read4'):
        if i%3==0:b=0
        if i%3==1:d=0
        if i%3==2:e=0
    n=a*1000+b*100+d*10+e
    graph=art("digits",str(n))
    if mode=='make4':
        return numeric("四位数的组成",f"{a} 个千、{b} 个百、{d} 个十和 {e} 个一，合起来是多少？",n,
             "从最高的千位开始写。","没有的计数单位不能跳过，用 0 占位。",
             f"千、百、十、个位上的数字分别是 {a}、{b}、{d}、{e}。写作 {n}。",hintArt=graph)
    if mode=='digit4':
        loc=k%4
        place='个十百千'[loc]
        digit=n//(10**loc)%10
        return numeric("四位数的数位",f"{n} 的{place}位上的数字是几？",digit,"从个位向左数数位。","从右往左分别是个位、十位、百位和千位。",
          f"{place}位上是 {digit}，表示 {digit*(10**loc)}。",hintArt=graph)
    if mode=='read4':
        return quiz("读出四位数",f"{n} 应该怎样读？",four_text(n),
          [four_text(n+100),four_text(n+1)],"先从千位读起，留心 0 所在的位置。","中间空着数位要读一个零，末尾的零不用读。看数位表再读一遍。",
          f"{n} 读作{four_text(n)}。读到每个非零数字时，把它和相应数位连起来。",hintArt=graph)
    if mode in ('compare4','greater4'):
        diff=[100,10,1000,1][i%4]
        high=n+diff
        if mode=='compare4':
            return choose("比较四位数","三个数中，哪一个最大？",high,[n,n-1],"先比千位，相同就往右看。",
               "找到第一处不相同的数位，在这一位上数字更大的数就更大。",
               f"{high} ＞ {n} ＞ {n-1}。先看不同的最高位。")
        return quiz("比较四位数",f"比较 {n} 和 {high}，选出较大的数。",str(high),[str(n),"两个数一样大"],
           "从左往右找到第一处不同。","先比千位，再比百位、十位和个位。",
           f"{high} 比 {n} 多 {diff}，所以 {high} 较大。")
    base=100 if mode=='round100' else 1000
    start=(n//base)*base
    remainder=[12,68,45,89,28,57,3,97][i%8]*(base//100)
    end=start+base
    value=start+remainder
    target=start if remainder<base//2 else end
    desc='整百数' if base==100 else '整千数'
    return choose("近似数 · "+desc,f"{value} 最接近下面哪一个{desc}？",target,[start,end,start-base],
          "先找它左右两边相邻的"+desc+"。",f"把 {value} 放在 {start} 和 {end} 之间。比较到两头的距离。",
          f"到 {start} 差 {remainder}，到 {end} 差 {base-remainder}。所以更接近 {target}。",hintArt=art("range",start,value,end))

def large_experience(mode,i,seed):
    n=1+(seed+i)%10
    if mode=='paper':
        return numeric("用一百张估计",f"每一摞有 100 张纸，已有 {n} 摞。一共多少张？",n*100,
           "每一摞表示一个百。","把 100、200、300 这样接着数，每数一个数就多一摞。",
           f"{n} 个百是 {n*100} 张。",unit='张',hintArt=art('hundreds',n,12))
    if mode=='paperadd':
        return numeric("用一百张估计",f"想凑齐 1200 张纸，已经有 {n*100} 张。每 100 张算一份，还差几份？",12-n,
            "1200 个一是 12 个百。",f"图里每格表示 100 张，已经有 {n} 格。",
            f"1200 里面有 12 个百，12 − {n} = {12-n}，还差 {12-n} 个 100 张。",unit='份',hintArt=art('hundreds',n,12))
    if mode=='walk':
        return numeric("分段数步数",f"走 100 步记一段。计划走 1200 步，已经走了 {n} 段，还要走多少步？",1200-n*100,
           "一共要走 12 段。",f"剩下 12 − {n} 段，一段有 100 步。",
           f"还要走 {12-n} 段，就是 {1200-n*100} 步。",unit='步',hintArt=art('hundreds',n,12))
    return numeric("分段数步数",f"把 {n*100} 步分成每 100 步一段，可以分成几段？",n,
         "看看总步数里有几个百。","从 100 开始，一百一百地数，直到题目中的总步数。",
         f"{n*100} 里有 {n} 个百，所以是 {n} 段。",unit='段')

def column_pair(mode,i,seed):
    # Select digits so the skill in the lesson (no carry, chained carry or
    # crossing a zero) is exactly the operation the learner actually encounters.
    k=seed+i
    short=(i+seed)%3==1
    plus=mode in ('add3','add3case','carry3','pluscase','chainplus')
    a=1+(k%4) if plus else 5+(k%5)
    b=1+(seed//3+i)%3 if not short else 0
    x=1+(k*3)%4
    y=1+(k//2)%4
    u=1+(k%4)
    v=1+(k//3)%4
    if mode in ('carry3','pluscase','chainplus'):
        u+=5
        v+=4
        if mode=='chainplus':x+=5;y+=4
    elif not plus:
        if mode in ('sub3','subcase'):
            x+=4;u+=4
        elif mode in ('acrosszero','zerocase'):
            x=0;v+=5
        elif mode=='chainminus':
            y+=5;v+=5
        else:
            x+=5;v+=5
    first=a*100+x*10+u
    second=b*100+y*10+v
    op="+" if plus else "−"
    total=first+second if plus else first-second
    story=mode.endswith("case")
    question=f"{first} {op} {second} = ？"
    if story:question=f"书架上有 {first} 本书，"+(f"又放上 {second} 本。现在有几本书？" if plus else f"借走 {second} 本。还剩几本书？")
    if plus:
        carry=(u+v)//10
        tens=x+y+carry
        top=tens//10
        tag="连续进位加法" if top else "笔算进位加法" if carry else "笔算不进位加法"
        hint="相同数位对齐，从个位加起。每一位满 10 就进 1。"
        demo=f"个位 {u} + {v} = {u+v}。"+(f"写 {total%10}，向十位进 1。" if carry else "个位不进位。")
        explain=f"十位 {x} + {y}"+(" + 1" if carry else "")+f" = {tens}。"+("再向百位进 1。" if top else "")+f"百位是 {total//100}。"
    else:
        borrow=int(u<v)
        across=int(x-borrow<y)
        tag="隔位退位减法" if x==0 else "连续退位减法" if across else "笔算退位减法" if borrow else "笔算不退位减法"
        hint="从个位开始减，不够减就向前一位借。借出的那一位也要跟着变。"
        if x==0:
            demo=f"十位是 0，先把 1 个百换成 10 个十，再把 1 个十换到个位。现在有 {a-1} 个百、9 个十和 {u+10} 个一。"
        else:
            demo=f"个位 {u} "+(f"不够减 {v}。从十位借 1，个位变成 {u+10}，十位剩 {x-1}。" if borrow else f"够减 {v}，十位不变。")
        explain=f"个位 {u+10*borrow} − {v} = {total%10}。"
        if across and x:explain+="十位还不够减，再向百位借 1。"
        explain+=f"十位 {x+10*across-borrow} − {y} = {total//10%10}。百位 {a-across} − {b} = {total//100}。"
    assert 0<total<1000
    return numeric(tag,question,total,hint,demo,demo+explain+f"{first} {op} {second} = {total}。",
            unit="本" if story else "",hintArt=art('vertical',op,first,second))

def arithmetic(mode,i,seed):
    k=seed+i
    if mode in ('tensadd','tensminus','estimate'):
        a=3+k%6
        b=2+(i+seed//2)%6
        if mode=='estimate':
            delta=[-3,2,1,-1,4,-4][k%6]
            first,second=10*a+delta,10*b+(1+i%3)
            guess=(a+b)*10
            return choose("估算两个数的和",f"把 {first} 和 {second} 分别看作最近的整十数，估一估，它们的和大约是几？",guess,
               [guess+10,guess-10],"先分别估两个加数，不用求准确的和。",
               f"{first} 靠近 {a*10}，再看看 {second} 靠近哪个整十数。",
               f"用 {a*10} 和 {b*10} 估算，{a*10} + {b*10} = {guess}。估计的和约为 {guess}。")
        if mode=='tensminus':a+=7
        plus=mode=='tensadd'
        op='+' if plus else '−'
        ans=(a+b if plus else a-b)*10
        return numeric("整十数口算",f"{a*10} {op} {b*10} = ？",ans,"把这些数都看成几个十。",
          f"先算 {a} {op} {b}，再想得到几个十。",f"{a} 个十{('加' if plus else '减')} {b} 个十，是 {ans//10} 个十，也就是 {ans}。")
    if mode in ('threeadd','threecase'):
        x=115+(k*17)%155
        y=134+(k*23)%159
        z=88+(k*11)%170
        n=x+y+z
        carry=(x%10+y%10+z%10)//10
        tens=x//10%10+y//10%10+z//10%10+carry
        q=f"{x} + {y} + {z} = ？" if mode=='threeadd' else f"三个班分别收集了 {x} 张、{y} 张和 {z} 张卡片。合起来有几张？"
        return numeric("三个数连加",q,n,"个位、十位、百位分别对齐。先把三个个位相加。",
          f"个位 {x%10} + {y%10} + {z%10} = {carry*10+n%10}，个位写 {n%10}。"+(f"向十位进 {carry}。" if carry else "个位不用进位。"),
          f"个位和是 {carry*10+n%10}，十位要把进上来的数也加上，得到 {tens}。百位最后是 {n//100}。检验一下，{x} + {y} = {x+y}，{x+y} + {z} = {n}。",
          unit='张' if mode=='threecase' else '',hintArt=art("vertical","+",x,y,z))
    return column_pair(mode,i,seed)

def geometry(mode,i,seed):
    k=seed+i
    if mode in ('flat','curve','face'):
        objects=['正方体','长方体','球','圆柱','正方形','长方形','圆','三角形']
        if mode=='face':
            name,question,a,b,d,why=[
             ('正方体','沿着一个面描一圈，得到什么图形？','正方形','圆','三角形','正方体的每个面都是正方形。'),
             ('圆柱','沿着底面描一圈，得到什么图形？','圆','长方形','三角形','圆柱的上、下两个底面都是圆。'),
             ('长方体','能在这个盒子上找到哪一种平面图形？','长方形','圆','三角形','图中的长方体有长方形的面。'),
             ('球','表面有什么特点？','整个表面是弯曲的。','有六个平平的面。','有三个尖角。','球的表面是曲面，没有平平的面。'),
             ('圆柱','哪一种说法正确？','有平面，也有曲面。','每个面都是正方形。','和球一样，没有平面。','圆柱的两个底面是平面，侧面是弯曲的。'),
             ('正方体','像图中这样的积木有几个平平的面？','6 个','4 个','8 个','上下、前后、左右，各有两个面，一共 6 个。')][k%6]
            return quiz("认识立体图形的面",f"观察{name}。{question}",a,[b,d],"找一件相似的东西，从不同方向观察。",
              "想想放在桌上时，哪一部分能平平地贴住桌面。",why,art=art('shapes',objects.index(name)))
        if mode=='flat':
            answer_group,other_group=([4,5,6,7],[0,1,2,3]) if k%2==0 else ([0,1,2,3],[4,5,6,7])
            label="平面图形" if k%2==0 else "立体图形"
            why="纸上描出的轮廓可以表示平面图形。实物有长、宽、高，可以用立体图形表示。"
        else:
            answer_group,other_group=([2,3,6],[0,1,4,5,7]) if k%2==0 else ([0,1,4,5,7],[2,3,6])
            label="有弯曲的边或面" if k%2==0 else "没有弯曲的边或面"
            why="圆有弯曲的边，球和圆柱有弯曲的面。长方体、正方体和多边形没有弯曲的边或面。"
        answer=answer_group[(k//2)%len(answer_group)]
        other=other_group[i%len(other_group)]
        third=other_group[(i+1)%len(other_group)]
        deck=[answer,other,third]
        import random
        random.Random(k).shuffle(deck)
        return quiz("图形分类",f"下面哪一个是{label}？" if mode=='flat' else f"下面哪一个{label}？",
           objects[answer],[objects[other],objects[third]],"先看题目让你按什么分类。",why,
           f"选{objects[answer]}。"+why,art=art("shapes",*deck))
    if mode=='cuboid':
        w=2+k%4
        d=1+(i+seed//3)%2
        h=1+(k//2)%3
        n=w*d*h
        return numeric("数小正方体","这个长方体摆得满满的，没有空洞。一共用了几个小正方体？",n,
            "先数一层，再看有几层。",f"一层有 {d} 排，每排有 {w} 块。把上面一层数清楚，下面也一样多。",
            f"每层 {w*d} 块，一共有 {h} 层。{' + '.join([str(w*d)]*h)} = {n}，包括被挡住的积木。",unit='个',art=art('cuboid',w,d,h))
    w=2+k%5
    h=2+(k//2)%3
    if mode=='squares':
        return numeric("在方格上拼图","这个长方形由几个小正方形拼成？",w*h,
          "一排有几格？有几排？",f"每行有 {w} 个小正方形，数一数共有几行。",
          f"{h} 行，每行 {w} 个，{h} × {w} = {w*h}（个）。",unit="个",art=art('squares',w,h))
    return numeric("图形的变化",f"每行方格数不变，给图形下边再添一整行。添好后一共有几格？",w*(h+1),
        "先找原来每行有几个方格。",f"添上 1 行后，共有 {h+1} 行。每行都是 {w} 个方格。",
        f"原来有 {w*h} 格，新添一行是 {w} 格。{w*h} + {w} = {w*(h+1)}（格）。",unit="格",art=art('squares',w,h),resultArt=art('squares',w,h+1,1))

def lower(f,i,seed):
    if f in ('units','segment','howmeasure','ruler','shift','meter','convert','decimal','readmeters','smallcm','bodypart','bodycount','span'):return measurement(f,i,seed)
    if f in ('timesword','timeseq','howmany','ratio','groupspair'):return multiples(f,i,seed)
    if f in ('clock','minuteclock','seconds','secondhand','timeunit','elapsed','endtime','tick','digital'):return time_tasks(f,i,seed)
    if f in ('multiply','multstory','divide2','divstory','inverse'):return two_digit(f,i,seed)
    if f in ('sortshape','sortcolor','sorttwo','vote','votemore','record','totalvote'):return statistics(f,i,seed)
    if f in ('make4','digit4','read4','compare4','greater4','near1000s','round100','thousand','near1000'):return magnitude(f,i,seed)
    if f in ('paper','paperadd','walk','hundredstep'):return large_experience(f,i,seed)
    if f in ('flat','curve','face','cuboid','squares','grow'):return geometry(f,i,seed)
    if f=='more':return remainder(f,i,seed)
    return arithmetic(f,i,seed)

def build(lib):
    register(lib,Path(__file__).with_name('texts').joinpath('mb.txt').read_text(encoding='utf8'),lower)

