from scripts.audit import read,ROOT,compare,inspect,BOOKS,expected
from curriculum.core import Library,action
from collections import Counter
import operator, re
import pytest
P=read(ROOT/'content/courses.json')
active=[b for b in BOOKS if any(x['book']==b for x in P['lessons'].values())]
def test_reference_maps():
    assert [len(expected(b)) for b in BOOKS]==[41,42,20,43,46,20]
    for b in active:assert not compare(P,b)
    table=expected('ea')
    assert next(x for x in table if x['code']=='ea0401')['title']=='Unit 4 Autumn'
    wrong={k:dict(v) for k,v in P['lessons'].items()}
    for r in wrong.values():
        if r['code']=='ea0401':r['title']='A different unit'
    mismatch=compare({'lessons':wrong},'ea')
    assert len(mismatch)==1 and mismatch[0]['expected'][2]=='Unit 4 Autumn'
    # Reusing the same position in a different edition or renaming the work is not a migration.
    ids=[]
    for title in ("Unit 1 Where's Kitty?",'Unit 1 A new term'):
        lib=Library()
        lib.add('eb0101',title,'test','test',review=[action('word','读一读','再读一遍','Read')])
        ids.append((next(iter(lib.lessons)),next(iter(lib.items)),next(iter(lib.items.values()))['point']))
    for i in range(3):assert ids[0][i]!=ids[1][i]
def test_activity_invariants():
    inspect(P,active,read(ROOT/'content/narration.json'))

def test_mathematics():
    """Recalculate independently for all machine-readable maths forms."""
    operations={'+':operator.add,'＋':operator.add,'−':operator.sub,'×':operator.mul,'÷':operator.truediv}
    totals=Counter()
    for q in P['items'].values():
        if not q['lesson'].startswith('m') or 'answer' not in q:continue
        p=q['prompt']; a=q['answer']
        if q['kind']=='parts':continue  # Recomputed in test_autumn.py
        display=q.get('art',{})
        checks=q.get('hintArt',{})
        tag=q['skill']
        nums=[int(i) for i in re.findall(r'\d+',p)]
        if display.get("type")=="pack":
            total,per=nums
            groups,left=map(int,re.findall(r'\d+',a))
            assert total==groups*per+left and 0<=left<per
            assert q['resultArt']['values']==[total,per,groups]
            totals['pack']+=1
        if '余数是几' in p or '商是几' in p and '÷' in p and len(nums)==2:
            assert int(a)==divmod(*nums)[int('余数是几' in p)],p
            totals['div']+=1
        if tag=="余数的范围":
            assert int(a)==nums[0]-1
        if checks.get('type')=='array':
            x,y=checks['values']
            if tag in ('相同加数连加','求相同几份的总数','用口诀算乘法') or '乘法口诀' in tag:
                assert int(a)==x*y,(p,a)
            elif '求商' in tag or tag in ('补全乘法算式','按每份的数量分'):
                assert int(a)==x,(p,a)
            elif tag=='平均分成几份':
                assert int(a)==y,(p,a)
            totals['array']+=1
        if display.get('type')=='abacus':assert int(a)==display['values'][0]
        if tag=='比较三位数':
            assert int(a)==max(map(int,q['options']))
        if tag=='购物找零':
            assert int(a)==nums[2]*10-nums[0]*10-nums[1]
        if tag=='购物合计':
            assert int(a)==sum(nums)
        if tag=='人民币换算':
            assert int(a)==nums[0]*10+nums[1]
        if checks.get('type')=='vertical' and len(checks['values'])==3 and q['kind']=='number':
            op,x,y=checks['values']
            assert int(a)==operations[op](x,y),(p,a)
            if tag=='不退位减法':assert x%10>=y%10
            if tag=='不进位加法':assert x%10+y%10<10
            if tag=='进位加法':assert x%10+y%10>=10
            if tag=='退位减法':assert x%10<y%10
            totals['columns']+=1
        if re.fullmatch(r'\d+ [×÷＋+−] \d+ = ？',p):
            assert int(a)==operations[p.split()[1]](*nums),p
            totals['equation']+=1
        # Explicit equalities in hints and solutions, except parts with a remainder or a longer expression.
        for text in (*q['hints'],q['why']):
            for part in re.split('[。！？、，]',text):
                match=re.fullmatch(r'\s*(\d+)\s*([×÷＋+−])\s*(\d+)\s*=\s*(\d+)\s*(?:（[^\d]*）)?\s*',part)
                if not match: continue
                x,op,y,z=match.groups()
                assert operations[op](int(x),int(y))==int(z),(p,part)
                totals['steps']+=1
    assert totals['array']>=200 and totals['steps']>=80 and totals['columns']>=60
    print(dict(totals))

