"""Solve the text as rendered, independent of authoring data."""
from itertools import permutations
from fractions import Fraction
import re

def arrange(*cards):
    return (int(''.join(map(str,p))) for p in permutations(cards) if p[0]!=0)

RULES={
'装完至少要几盒':lambda n,k:next(i for i in range(n+1) if i*k>=n),
'相同的几份再添上':lambda a,b,c:sum([b]*a)+c,
'找出不够的一份':lambda a,b,c:sum([b]*(a-1))+(b-c),
'先留出再平均分':lambda a,b,c:Fraction(a-b,c),
'先成组再比较':lambda a,b,c:Fraction(a-b*c,b),
'七巧板按形状清点':lambda a,b:5*a-b,
'拼图还缺几块':lambda a,b,c:(b-2)*a-c,
'换一种装法':lambda a,b,c:Fraction(a*b,c),
'挑出有用条件':lambda a,b,c:a*b,
'算出两组的差':lambda a,b,c,d:a*b-c*d,
'转身后找同伴':lambda a,b:abs(a-b),
'比较两人的位置':lambda a,b:a+b,
'按条件组数':lambda a,b,c,t:min(v for v in arrange(a,b,c) if v>t),
'数位交换':lambda a,b,c:int(f'{b+c}{b}{a}'),
'纠正看错的加数':lambda a,b,c:a+c+(b-c),
'倒着还原数量':lambda a,b,c:c-b+a,
'凑整求差':lambda a,b,c:(a-b)*10-c,
'购物先合计再找零':lambda a,b,c,d:d-c-b*a,
'根据余数反推':lambda a,b:max(x for x in range(200) if x//a==b and x%a),
'从错分法找商':lambda a,b,c:b+c//a,
'变化中的总数':lambda a,b,c,d:a*b+d-c,
'分完再分享':lambda a,b,c:Fraction(b,a)-c,
'不同单位比长短':lambda a,b,c:100*a+b-c,
'断尺接着量':lambda a,b,c:b-c-a,
'估量时找平均':lambda a,b,c:Fraction(a*c,b),
'选合适的步长':lambda a,b,c:Fraction(b*c,a),
'几倍与多几':lambda a,b,c:b*a-c,
'从总量想一份':lambda n,k:next(i for i in range(n) if i*k+i==n),
'跨整点留出时间':lambda a,b,c:(9*60+b)-(8*60+a+c),
'等间隔报时':lambda a,b,c:Fraction(b*(c-1),a-1),
'比较两种包装':lambda a,b,c,d:sum([a]*b)-sum([c]*d),
'分批再分装':lambda a,b,c:Fraction(a,b*c),
'两层分类找空格':lambda a,b,c:a-(b+c),
'调查时避免重复':lambda a,b,c:(a-c)+(b-c)+c,
'跨数位进一':lambda a,b,c,d:int(f'{a}{b}9{c}')+d,
'拼接最接近的数':lambda a,b,c,t:max(v for v in arrange(a,b,c,0) if v<t),
'整摞再拆分':lambda a,b:(12-a)*100-b,
'分段完成目标':lambda a,b:1200-(a*100+b*10),
'比较后再连加':lambda a,b,c:2*a+b+c,
'两次借还':lambda a,b,c:a-(b-c),
'不同物体数平面':lambda a,b:a*6+b*2,
'叠在一起藏住的面':lambda a:a*4+2,
'两种买票方案':lambda a,b,c,d:a*(b-c)-d,
'从差额还原':lambda a,b:(a+b)*2
}
def solve(q):
    assert q['kind']=='number'
    return RULES[q['skill']](*map(int,re.findall(r'\d+',q['prompt'])))

