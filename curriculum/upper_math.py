"""苏教二上 · practice activities use the same identifiers as their own lessons."""
from pathlib import Path
from .core import art,quiz
from .mathkit import register,choose,numeric,fact,chant,CN
from .math import textpack

def tangram(mode,i,seed):
    shape=["大三角形","大三角形","中三角形","正方形","小三角形","小三角形","平行四边形"]
    if mode=="tcolor":
        k=(i+seed)%7
        answer=shape[k]
        return quiz("认七巧板",f"仔细看，第 {k+1} 块是哪种图形？",answer,
            ["正方形","平行四边形"] if "三角" in answer else ["三角形","正方形" if k==6 else "平行四边形"],
            "沿着这块板的边走一圈，先数一数边。","三角形有三条边。四条边一样长、四个角都方方正正的是正方形。",
            f"第 {k+1} 块是{answer}。把它转一转，形状和大小都不变。",art=art("tangramView",k+1))
    if mode=="tparts":
        name,result=[("三角形",5),("大小相同的大三角形",2),("正方形",1),("小三角形",2),("有四条边的板",2),("中三角形",1),("比小三角形大的三角形",3),("比大三角形小的三角形",3)][(i+seed)%8]
        return choose("七巧板的组成",f"这一副七巧板里有几块{name}？",result,[result+1,result-1],
          "看清楚问的是哪一类图形。","依次看 1 到 7 号板。三角形有大、中、小三种大小。",
          f"有 {result} 块{name}。1、2 是大三角形，3 是中三角形，5、6 是小三角形，4 和 7 有四条边。",art=art("tangramView",0))
    questions={
      "tjoin":[
       ("两块小三角形用最长的边贴在一起，外面是什么形状？","正方形","圆形","长长的线","把两个正正的角放在外面相对的位置。","最长边重合，外面是四条一样长的边和四个直角，正好拼成正方形。"),
       ("哪两块板可以拼成和 4 号板一样的正方形？","5 号和 6 号","1 号和 2 号","2 号和 3 号","选两块一样小的三角形。","两个小三角形沿长边合起来，刚好是 4 号板那么大的正方形。"),
       ("翻转一块三角形后，有什么保持不变？","三条边的长度","一定有两个新角","一定会多出一条边","比较翻转前后的边。","翻转只改变朝向，板没有拉长，边的长度不变。"),
       ("想拼一个大一点的三角形，应该怎么做？","试着让两条一样长的边贴紧","让两块板完全重叠","把两块板隔得很远","拼起来时，板之间不能有空隙。","两块小三角形把短边拼在一起，适当转动，就能得到一个更大的三角形。"),
       ("可以用整副七巧板严丝合缝拼成什么？","正方形","边缘光滑的圆","椭圆","看七块板的边是弯线还是直线。","图里七块板拼成一个正方形，直边无法围出真正的圆。"),
       ("两块小三角形完全叠在一起，算拼成新图形了吗？","没有，两块重叠了","拼成了大正方形","拼成了圆","看两块板有没有互相盖住。","拼图要移开重叠的部分，把边靠在一起再观察。")],
      "tstory":[
       ("七巧板是哪个国家流传下来的拼图玩具？","中国","英国","法国","它是一种中国传统益智玩具。","七巧板源自中国，同样的七块板能拼出许多图案。"),
       ("拼好的小船变成小鸟，什么一定没变？","用的还是原来的七块板","每块板都留在原地","外形完全没变","板在移动，数一数总块数。","移动和转动可以改变图案，用的板仍然是七块。"),
       ("想把拼好的图案讲清楚，哪句有帮助？","我用两块小三角形做耳朵。","这个真好看。","我今天很开心。","说一说什么图形放在什么位置。","指出每块板的形状、位置和用途，别人就能跟着拼。"),
       ("整副七巧板少了一块，哪种办法能查出少了谁？","按形状和大小分类再数","再拿七块新的","把板堆起来不看","对照正方形原图里的编号。","按大、中、小三角形和两块四边形核对，更容易发现少了哪一块。"),
       ("怎样让小船的帆朝向另一边？","转一转或翻一翻三角形","剪掉一块板","在板上加胶水","观察板的方向。","换个朝向，边的长度和形状都保持不变。"),
       ("把七巧板拼法记在纸上，最有用的是哪一步？","描出各块板的分界线","只写今天的日期","只画一个小点","怎样让家人也知道每块的位置？","画出轮廓和里面的分界线，就能照着图再拼一次。")]
    }
    q,a,b,c,h,w=questions[mode][(i+seed)%6]
    return quiz("拼图的方法" if mode=="tjoin" else "认识传统拼图",q,a,[b,c],h,
        "看图，把每块板的编号、大小和方向对起来。"+w.split('。')[0]+"。",w,art=art("tangramView",0))

def directions(mode,i,seed):
    labels="北东南西"
    k=(i+seed)%4
    if mode=="compass":
        d=(i//4+seed)%3+1
        prompt=f"我面朝{labels[k]}站好，{['前','右','后','左'][d]}面是哪一方？"
        target=(k+d)%4
        return quiz("面向与方向",prompt,labels[target],[labels[(target+1)%4],labels[(target+2)%4]],
          "想象把方向盘转到你面朝的方向。",f"在图上先找到{labels[k]}面，再转过身去试一试。",
          f"面向{labels[k]}，背后是{labels[(k+2)%4]}，右面是{labels[(k+1)%4]}，左面是{labels[(k+3)%4]}。",hintArt=art("map",0))
    places=["图书角","讲台","书柜","门口"]
    turn=(seed+i//4)%4
    po=places[turn:]+places[:turn]
    rev=mode=="route"
    a=(k+2)%4 if rev else k
    prompt=f"从{po[k]}回到座位，要向哪边走？" if rev else f"{po[k]}在座位的哪一面？"
    return quiz("看图说方向",prompt,labels[a],[labels[(a+1)%4],labels[(a+2)%4]],
       "先找到出发的位置，注意图上的北方。","图中上面是北，右面是东。向相反方向走时，东和西对换，南和北对换。",
       f"从座位向{labels[k]}到{po[k]}。从{po[k]}返回，就要向{labels[(k+2)%4]}走。",art=art("map",*po))

def places(mode,i,seed):
    k=(i+seed)%8+1
    tens=(seed//2+2*i)%10
    ones=(seed+i*3)%10
    if mode in ("hundred","next100"):
        if mode=="hundred":
            n=10-k
            return numeric("十个十是一百",f"已经有 {k} 捆小棒，每捆 10 根。再加几捆就有 100 根？",n,
             "100 根是几个十？","每个方框表示一捆，数数还空着几个。",f"10 个十是 100，10 − {k} = {n}，再加 {n} 捆。",
             unit="捆",hintArt=art("tens",k))
        return numeric("数到一百",f"从 {100-k} 开始，一个一个往后数，数几下就到 100？",k,
             "起点不算一步，从下一个数开始。","从小数走到大数，每走一步增加 1。",f"{100-k} 和 100 相差 {k}，要数 {k} 下。",unit="下",hintArt=art("line",100-k,100))
    if mode=="make" and i%2==0:tens=0
    n=k*100+tens*10+ones
    graphic=art('digits',str(n))
    if mode=='make':
        return numeric("三位数的组成",f"{k} 个百、{tens} 个十和 {ones} 个一合起来是多少？",n,
            "从百位开始填，没有的数位要写 0。","百位、十位、个位从左到右排好，照顺序读数字。",
            f"{k*100} + {tens*10} + {ones} = {n}。十位上的数字是 {tens}。",hintArt=graphic)
    if mode=='beads':
        return numeric("看算盘读数","算盘上拨出的数是多少？",n,
              "只看靠梁的珠子，一颗上珠表示 5，一颗下珠表示 1。","从左到右，每一档分别读百、十、个。先算上珠，再数下珠。",f"百位是 {k}，十位是 {tens}，个位是 {ones}。合起来是 {n}。",art=art("abacus",n))
    if mode=='beadval':
        lo=k%5
        return choose("算盘上的珠子",f"个位有 1 颗上珠和 {lo} 颗下珠靠梁，个位是几？",5+lo,[lo+1,lo,lo+3],
          "一颗上珠和一颗下珠表示的数不同。","上珠先算 5，再一个一个数下珠。",f"5 + {lo} = {5+lo}，个位是 {5+lo}。",hintArt=art("abacus",5+lo))
    if mode=='value':
        return numeric("认清数位",f"{n} 的十位上是几？",tens,"从右向左数数位。","个位在最右边，它左边紧挨着的是十位。",
            f"{n} 的十位上是 {tens}，表示 {tens} 个十。",hintArt=graphic)
    if mode=='compare':
        other=n+10+ones
        return choose("比较三位数","哪个数最大？",other,[n,n-1],"先比较百位，百位相同再比十位。",
            "把三个数的数位对齐，从最高位一位一位比较。",f"{other} > {n} > {n-1}，所以最大的是 {other}。")
    if mode=='sequence':
        n=k*100
        return numeric("跨整百数数",f"按规律填数。{n-2}，{n-1}，□，{n+1}。",n,
            "每次往后数 1。","个位、十位都是 9，再加 1 会向百位进一。",f"{n-1} 的下一个数是 {n}，再往后是 {n+1}。",hintArt=art("line",n-2,n+1))
    raise ValueError(mode)


def money(mode,i,seed):
    k=(i+seed)%7+1
    m=(i*3+seed)%8+1
    r=(i+seed)%3
    goods=["一块橡皮","一支铅笔","一本小册子"]
    if mode=="exchange":
        return numeric("人民币换算",f"{k} 元 {m} 角一共是多少角？",10*k+m,"先把元换成角。",
                       f"1 元是 10 角，{k} 元就是 {k*10} 角。",f"{k*10} 角加 {m} 角，一共 {k*10+m} 角。",unit='角',
                       hintArt=art('coins',k,m))
    if mode=="fen":
        return numeric("角和分",f"{k} 角是多少分？",10*k,"一角可以换几分？",f"把 10 分看作一组，这里有 {k} 组。",
            f"1 角是 10 分，{k} 角是 {10*k} 分。",unit='分')
    if mode=="buy":
        return numeric("购物找零",f"{goods[r]}卖 {k} 元 {m} 角。付 10 元，找回多少角？",100-k*10-m,
          "先把两笔钱都换成角，再相减。",f"10 元是 100 角。价格是 {k*10+m} 角。",
          f"100 − {k*10+m} = {100-k*10-m}，所以找 {100-k*10-m} 角，也就是 {9-k} 元 {10-m} 角。",unit="角",art=art('price',goods[r],k,m))
    if mode=="total":
        first=m+2
        return numeric("购物合计",f"一本书 {first} 元，一本练习本 {k} 元。各买一本，一共多少元？",first+k,
          "两样东西都要付钱，先找到两个价钱。",f"把书的 {first} 元和练习本的 {k} 元合起来。",
          f"{first} + {k} = {first+k}（元），也可以用总数减去一个价格检查。",unit="元")
    if mode=="pay":
        return choose("选择付款金额",f"付 {k} 元 {m} 角，哪种钱数正好？",k*10+m,[k*10+m+1,(k+1)*10+m,k*10],
            "不找钱，也不能少付。",f"先把 {k} 元换成 {k*10} 角，再加上零头。",f"{k} 元 {m} 角等于 {k*10+m} 角。",
            lambda n:f"{n} 角",art=art("price",goods[r],k,m))
    raise ValueError(mode)

def calculate(mode,i,seed):
    k=i+seed
    op={"plainadd":"+","plainsub":"−","carry":"+","borrow":"−"}[mode]
    a=2+k%4
    b=1+(k//3)%3
    x=1+(k*3)%4
    y=1+(k//2)%4
    if mode=="carry":x+=5;y+=4
    if mode=="plainsub":a,b=max(a,b)+2,min(a,b);x,y=max(x,y),min(x,y)
    if mode=="borrow":a,b=max(a,b)+3,min(a,b);y+=5
    if i>=8:
        a=1 if mode=='carry' else 9
        if i==9:b=4
    first=a*10+x
    second=b*10+y
    plus=op=="+"
    n=first+second if plus else first-second
    if mode=="carry":
        step=f"个位 {x} ＋ {y} = {x+y}。满 10 个一，换成 1 个十。"
        end=f"十位要算 {a} ＋ {b} ＋ 1 = {a+b+1}。"
    elif mode=="borrow":
        step=f"个位 {x} 不够减 {y}，向十位借 1 个十。{x+10} − {y} = {x+10-y}。"
        end=f"十位还剩 {a-1} 个十，再减 {b} 个十。"
    else:
        step=f"先算个位，{x} {op} {y} = {n%10}。"
        end=f"再算十位，{a} {op} {b} = {n//10}。"
    skill=dict(plainadd='不进位加法',plainsub='不退位减法',carry='进位加法',borrow='退位减法')[mode]
    ask=f"{first} {op} {second} = ？"
    unit=""
    if i%3==1:
        unit="张"
        ask=f"有 {first} 张彩纸，"+(f"又买 {second} 张。现在共有几张？" if plus else f"用掉 {second} 张。还剩几张？")
    return numeric(skill,ask,n,"个位和个位算，十位和十位算。想想个位要不要换一个十。",step,
         f"{step}{end}所以 {first} {op} {second} = {n}。",unit=unit,hintArt=art("vertical",op,first,second))

def remainder(mode,i,seed):
    k=seed+i
    d=3+k%6
    q=2+(k//2)%6
    r=1+k%(d-1)
    n=q*d+r
    calc=f"{d} × {q} = {q*d}，{n} − {q*d} = {r}。"
    why=calc+f"商是 {q}，余数是 {r}。余数要比 {d} 小。"
    if mode=='bound':
        return choose("余数的范围",f"一个数除以 {d}，余数最大是几？",d-1,[d,d+1],
             "够再分一组时，就不能算剩下的。",f"余下 {d} 个时，正好又能分一组。",f"余数必须小于 {d}，最大是 {d-1}。")
    if mode=='more':
        return numeric("解决实际问题 · 还要一组",f"{n} 人坐船，每条船最多坐 {d} 人。让所有人都上船，至少要几条船？",q+1,
              "坐满几条船后，剩下的人也要有船坐。",calc+f"还有 {r} 人没有座位。",f"{q} 条坐满，剩下的 {r} 人还要一条。至少要 {q+1} 条船。",unit='条')
    if mode=='rem':
        return numeric("算余数",f"{n} ÷ {d}，余数是几？",r,"先找不超过总数的最大乘积。",f"{d} × {q} = {d*q}，如果再加 {d} 就超过 {n} 了。",why)
    if mode=='quot':
        return numeric("有余数的除法求商",f"{n} ÷ {d}，商是几？",q,
            f"想 {d} 的口诀，得数要靠近 {n}，还要小于 {n}。",f"比较 {d*q} 和 {d*(q+1)}，都可以用 {d} 乘一个整数得到。",why)
    if mode=='checkrem':
        return quiz("检查余数",f"{n} 个青团，每盒装 {d} 个，最多装满几盒？还剩多少？",
           textpack(q,r),[textpack(q-1,d+r),textpack(q,r+1)],
           "先把装满的数量和剩下的数量加起来，看总数对不对。",calc,why,hintArt=art("vertical","−",n,d*q))
    raise ValueError(mode)

def upper(f,i,seed):
    if f.startswith("t") and f!="total":return tangram(f,i,seed)
    if f in ('compass','route','locate'):return directions(f,i,seed)
    if f in ('beads','beadval','make','hundred','next100','value','compare','sequence'):return places(f,i,seed)
    if f in ('exchange','fen','buy','total','pay'):return money(f,i,seed)
    if f in ('plainadd','plainsub','carry','borrow'):return calculate(f,i,seed)
    if f in ('quot','rem','checkrem','more','bound'):return remainder(f,i,seed)
    return fact(f,i,seed)

def build(lib):
    register(lib,Path(__file__).with_name('texts').joinpath('ma.txt').read_text(encoding='utf8'),upper)

