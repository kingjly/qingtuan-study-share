"""Arithmetic and hands-on tasks. Calculations and explanations share the same operands."""
from .core import action, art, quiz

def textpack(q,r):
    return f"{q} 盒，剩 {r} 个"

def dumplings(n:int,d:int):
    q,r = divmod(n,d)
    assert q>1 and r
    hint=f"剩下的青团，还够再装一盒吗？每盒要装满 {d} 个。"
    demo=f"每 {d} 个圈在一起。看看框外的青团，还能圈出一组吗？"
    return quiz("有余数的除法 · 判断余数",
        f"{n} 个青团，每盒装 {d} 个。最多装满几盒，还剩几个？",
        textpack(q,r),[textpack(q-1,d+r),textpack(q+1,0)],
        hint,demo,
        f"{q} 盒用掉 {q*d} 个，剩 {r} 个，凑不够一盒。{n} ÷ {d} = {q}（盒）…… {r}（个）。余数 {r} 比 {d} 小。",
        art=art("pack",n,d,0),hintArt=art("pack",n,d,q-1),resultArt=art("pack",n,d,q))

def pack_lesson(lib):
    qs=[dumplings(n,d) for n,d in [(14,4),(17,5),(19,3),(23,6),(27,4),(11,3),(26,5),(31,7),(13,5),(15,4),(20,6),(25,3),(29,6),(21,4),(38,7)]]
    lib.add("ma0901","有余数除法的意义","青团装盒","分一分，看剩下的够不够再装一盒。",
        preview=[action("平均分","拿 11 个小物件，试着装盒","可以用棋子代替青团。每 4 个放一堆，先猜一猜，会不会剩下？","检查每堆都是 4 个。剩下 3 个，还差 1 个才能再放一堆。",art=art("pack",11,4,0)),qs[5]],
        review=qs[:5],practice=qs[6:11],variants=qs[11:],
        extend=[action("设计装盒方案","给点心铺想两种装法","拿 17 个小物件。先每 3 个装一盒，再每 5 个装一盒。画出装满的盒子，把没装进去的圈起来。","两种装法都剩 2 个。每盒 3 个时装满 5 盒，每盒 5 个时装满 3 盒。说说哪种更省盒子。")])

def build(lib):
    pack_lesson(lib)
    from .upper_math import build as upper
    upper(lib)
    from .lower_math import build as lower
    lower(lib)

