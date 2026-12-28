"""Recompute the results from visible data, without importing the question generators."""
import json, math, re
from collections import Counter
from pathlib import Path
pack=json.loads((Path(__file__).resolve().parents[1]/'content/courses.json').read_text(encoding='utf8'))

def digits(s):
    return [int(t) for t in re.findall(r'\d+',s)]
def read_chinese(s):
    result=pending=0
    for c in s:
        if c in '千百十':
            result+=pending*{'十':10,'百':100,'千':1000}[c]
            pending=0
        else:pending='零一二三四五六七八九'.index(c)
    return result+pending
def time_number(nums):
    return (nums[0]%12)*60+(nums[1] if len(nums)>1 else 0)

def test_diagrams_and_conversions():
    checks=Counter()
    for q in pack['items'].values():
        if not (q['lesson'].startswith('mb') and 'answer' in q):continue
        p=q['prompt']
        answer=q['answer']
        a=int(answer) if answer.isdigit() else answer
        nums=digits(p)
        skill=q['skill']
        pic=q.get('art') or q.get('hintArt') or {}
        kind=pic.get('type')
        v=pic.get('values',[])
        result=None
        if q.get("challenge"):
            from extra_math import solve
            result=solve(q)
        elif skill=='用同样的单位量':result=v[0]
        elif kind=='ruler':
            assert 0<=v[0]<v[1]<=12
            result=v[1]-v[0]
        elif skill=='米和厘米':
            result=100*nums[0]+sum(nums[1:])
        elif skill=='小数表示长度':
            if q['kind']=='choice':result=f"{nums[0]}.{nums[1]:02} 米"
            elif '合起来' in p:result=100*nums[0]+nums[1]
            else:result=nums[1]
        elif skill=='用身体尺估测':
            result=nums[1]//nums[0] if '需要几拃' in p else math.prod(nums)
        elif skill=='认识倍数':
            result=v[1] if q['kind']=='number' else f'蓝点是红点的 {v[1]} 倍'
        elif skill=='求一个数的几倍':
            result=math.prod(nums) if q['kind']=='number' else f'{nums[0]} × {nums[1]}'
        elif skill=='求一个数是另一个数的几倍':
            result=nums[1]//nums[0]
        elif skill in ('认识钟面时间','电子钟和指针钟'):
            assert 1<=v[0]<=12 and 0<=v[1]<60
            right=[o for o in q['options'] if time_number(digits(o))==time_number(v)]
            assert right==[a],(v,a,right)
            checks[skill]+=1
            continue
        elif skill=='看分针':result=v[1]
        elif skill=='认识秒针':result=v[2]
        elif skill=='分和秒的换算':result=60-nums[0]
        elif skill=='计算经过的时间':
            assert nums==v
            result=(time_number(v[2:])-time_number(v))%720
        elif skill=='推算结束时刻':
            t=time_number(nums)+nums[2]
            result=f"{t//60%12 or 12}:{t%60:02}"
        elif skill=='钟表上的一圈':result=nums[1]*5
        elif skill=='两位数乘一位数':
            assert nums[0]%10*nums[1]<=9 and math.prod(nums)<100
            result=math.prod(nums)
        elif skill=='两位数除以一位数':
            assert nums[0]//10%nums[1]==0 and nums[0]%10%nums[1]==0
            result=nums[0]//nums[1]
        elif skill=='乘除互相检查':
            result=f'{nums[0]*nums[1]} ÷ {nums[1]} = {nums[0]}'
        elif kind=='tokens':
            labels=[('红色' if n<3 else '蓝色')+('圆形','三角形','正方形')[n%3] for n in v]
            result=sum(p.split('几个')[1].replace('图形','').strip('？') in s for s in labels)
        elif kind=='chart':
            data=dict(zip(('画画','唱歌','跳绳'),v))
            names=re.findall('画画|唱歌|跳绳',p)
            assert max(v)<=9
            result=sum(v) if not names else data[names[0]]-sum(data[name] for name in names[1:])
        elif kind=='tallies':result=v[0]
        elif skill=='认识一千':result=10-nums[0]
        elif skill=='数到一千':result=1000-nums[0]
        elif skill=='四位数的组成':result=int(''.join(map(str,nums)))
        elif skill=='四位数的数位':result=int(str(nums[0])['千百十个'.index(p.split('的')[1][0])])
        elif skill=='读出四位数':
            assert [o for o in q['options'] if read_chinese(o)==nums[0]]==[answer]
            checks[skill]+=1
            continue
        elif skill=='比较四位数':result=max(nums or list(map(int,q['options'])))
        elif kind=='range':
            assert v[0]<v[1]<v[2] and nums[0]==v[1]
            n=1000 if '整千' in p else 100
            result=round(nums[0]/n)*n
        elif skill=='用一百张估计':
            result=100*nums[1] if '每一摞' in p else (1200-nums[1])//100
        elif skill=='分段数步数':result=1200-100*nums[2] if '计划' in p else nums[0]//100
        elif skill=='整十数口算':result=sum(nums) if '+' in p else nums[0]-nums[1]
        elif skill=='估算两个数的和':result=sum(round(n,-1) for n in nums)
        elif skill=='三个数连加':result=sum(nums)
        elif kind=='vertical':
            op,x,y=v
            result=x+y if op=='+' else x-y
            carry=x%10+y%10>=10
            borrow=x%10<y%10
            if '不进位' in skill:assert not carry
            if '不退位' in skill:assert not borrow
            if '连续进位' in skill:assert carry and x%100+y%100>=100
            if '连续退位' in skill:assert borrow and x%100<y%100
            if '隔位退位' in skill:assert borrow and x//10%10==0
        elif skill=='图形分类':
            choices=['正方体','长方体','球','圆柱','正方形','长方形','圆','三角形']
            assert set(choices[i] for i in v)==set(q['options'])
            good=range(4) if '立体' in p else range(4,8) if '平面' in p else {0,1,4,5,7} if '没有' in p else {2,3,6}
            assert [choices[i] for i in v if i in good]==[a]
            checks[skill]+=1
            continue
        elif kind=='cuboid':result=math.prod(v)
        elif kind=='squares':
            result=math.prod(v)+(v[0] if '添' in p else 0)
            if q.get('resultArt'):assert math.prod(q['resultArt']['values'])==result
        elif '还要一组' in skill:result=math.ceil(nums[0]/nums[1])
        elif skill=='选择长度单位':
            if any(item in p for item in ('练习本','铅笔','橡皮','筷子')):result='厘米'
            else:
                assert any(item in p for item in ('大巴车','教室门','双人床','教室'))
                result='米'
        elif skill=='测量的方法':
            result='每片纸的长度相同' if '比较' in p else '从一端起，一片紧接一片'
        elif skill=='选择身体尺':
            if '小纽扣' in p or '笔帽' in p:result='手指的宽度'
            elif '房间' in p or '走廊' in p:result='一步的长度'
            else:
                assert '书的高度' in p or '桌面' in p
                result='一拃'
        elif skill=='选择时间单位':
            result='小时' if '睡觉' in p else '秒' if '短词' in p or '短句' in p else '分'
        elif skill=='认识立体图形的面':
            result={
              '观察长方体。能在这个盒子上找到哪一种平面图形？':'长方形',
              '观察圆柱。哪一种说法正确？':'有平面，也有曲面。',
              '观察正方体。沿着一个面描一圈，得到什么图形？':'正方形',
              '观察正方体。像图中这样的积木有几个平平的面？':'6 个',
              '观察球。表面有什么特点？':'整个表面是弯曲的。',
              '观察圆柱。沿着底面描一圈，得到什么图形？':'圆'
            }[p]
        else:raise AssertionError((skill,p))
        assert result==a, (p,v,result,a)
        checks[skill]+=1
    print('二下数学复算或规则比对',sum(checks.values()),'项',len(checks),'种')
    assert len(checks)==77 and sum(checks.values())==810

