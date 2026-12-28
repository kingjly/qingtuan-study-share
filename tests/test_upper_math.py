"""Recalculate grade 2A from the printed prompt and the operands in each drawing."""
from collections import Counter
import math,re,json
from pathlib import Path
from fractions import Fraction

ROOT=Path(__file__).resolve().parents[1]
def numbers(s):return list(map(int,re.findall(r'\d+',s)))

def check(q):
    tag=q['skill']
    p=q['prompt']
    values=q.get('art',{}).get('values',[])
    n=numbers(p)
    dirs='北东南西'
    if tag in ('有余数的除法 · 判断余数','检查余数'):
        whole,left=divmod(*n)
        solutions=[o for o in q['options'] if numbers(o)==[whole,left]]
        assert len(solutions)==1 and n[1]>left>0
        return solutions[0]
    if tag=='认识几个几':return f'{values[0]} 个 {values[1]}'
    if tag=='相同加数连加':return sum([n[1]]*n[0])
    if tag=='乘法的含义':
        matching=[o for o in q['options'] if '×' in o and math.prod(numbers(o))==sum(n)]
        assert len(matching)==1 and len(set(n))==1
        return matching[0]
    if tag in ('求相同几份的总数','用口诀算乘法') or '的乘法口诀' in tag:return math.prod(n)
    if tag=='补全乘法算式':
        assert n[1]%n[0]==0
        return n[1]//n[0]
    if tag=='平均分':return f'每盘都放 {Fraction(*n)} 颗'
    if tag in ('平均分成几份','按每份的数量分') or '口诀求商' in tag:return Fraction(*n)
    if tag=='选择除法算式':return f'{n[0]} ÷ {n[1]}'
    shapes=['大三角形','大三角形','中三角形','正方形','小三角形','小三角形','平行四边形']
    if tag=='七巧板的组成':
        shape=p.partition('几块')[-1].rstrip('？')
        if shape=='三角形':return sum('三角形' in s for s in shapes)
        if shape=='有四条边的板':return sum('三角形' not in s for s in shapes)
        if shape=='比小三角形大的三角形':return sum(s in ('中三角形','大三角形') for s in shapes)
        if shape=='比大三角形小的三角形':return sum(s in ('小三角形','中三角形') for s in shapes)
        return shapes.count(shape.removeprefix('大小相同的'))
    if tag=='认七巧板':
        assert values==n
        return shapes[n[0]-1]
    if tag in ('拼图的方法','认识传统拼图'):
        return {
            '两块小三角形用最长的边贴在一起，外面是什么形状？':'正方形',
            '翻转一块三角形后，有什么保持不变？':'三条边的长度',
            '想拼一个大一点的三角形，应该怎么做？':'试着让两条一样长的边贴紧',
            '可以用整副七巧板严丝合缝拼成什么？':'正方形',
            '两块小三角形完全叠在一起，算拼成新图形了吗？':'没有，两块重叠了',
            '哪两块板可以拼成和 4 号板一样的正方形？':'5 号和 6 号',
            '想把拼好的图案讲清楚，哪句有帮助？':'我用两块小三角形做耳朵。',
            '怎样让小船的帆朝向另一边？':'转一转或翻一翻三角形',
            '把七巧板拼法记在纸上，最有用的是哪一步？':'描出各块板的分界线',
            '七巧板是哪个国家流传下来的拼图玩具？':'中国',
            '拼好的小船变成小鸟，什么一定没变？':'用的还是原来的七块板',
            '整副七巧板少了一块，哪种办法能查出少了谁？':'按形状和大小分类再数'
        }[p]
    if tag=='乘除连算':return Fraction(n[0],n[1])*n[2]
    if tag=='面向与方向':
        front=dirs.index(p[3])
        return dirs[(front+(1 if '右面' in p else 2))%4]
    if tag=='看图说方向':
        i,=[i for i,s in enumerate(values) if s in p]
        return dirs[(i+(2 if '回到' in p else 0))%4]
    if tag=='十个十是一百':return (n[2]-n[0]*n[1])//n[1]
    if tag=='数到一百':return n[1]-n[0]
    if tag=='三位数的组成':return 100*n[0]+10*n[1]+n[2]
    if tag=='认清数位':return n[0]//10%10
    if tag=='比较三位数':return max(map(int,q['options']))
    if tag=='跨整百数数':
        assert n[2]==n[1]+2==n[0]+3
        return n[1]+1
    if tag=='看算盘读数':return values[0]
    if tag=='算盘上的珠子':return 5*n[0]+n[1]
    if tag in ('不进位加法','进位加法','购物合计'):return sum(n)
    if tag in ('不退位减法','退位减法'):return n[0]-n[1]
    if tag=='人民币换算':return 10*n[0]+n[1]
    if tag=='选择付款金额':
        assert values[1:]==n
        return f'{10*n[0]+n[1]} 角'
    if tag=='角和分':return n[0]*10
    if tag=='购物找零':return n[2]*10-n[0]*10-n[1]
    if tag=='有余数的除法求商':return n[0]//n[1]
    if tag=='算余数':return n[0]%n[1]
    if tag=='余数的范围':return n[0]-1
    if '还要一组' in tag:return math.ceil(Fraction(*n))
    raise AssertionError(tag)

def test_all_upper_answers():
    pack=json.loads((ROOT/'content/courses.json').read_text('utf8'))
    counts=Counter()
    for q in pack['items'].values():
        if not q['lesson'].startswith('ma') or 'answer' not in q:continue
        if q['kind']=='parts':continue  # Recomputed in test_autumn.py
        from extra_math import solve
        value=solve(q) if q.get("challenge") else check(q)
        assert str(value)==q['answer'],(q['skill'],q['prompt'],q['answer'],value)
        counts[q['skill']]+=1
    print('二上数学复算或规则比对',sum(counts.values()),'题',len(counts),'类')
    assert sum(counts.values())==758

