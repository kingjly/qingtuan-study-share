"""Independent checks for the target sound, written clue and image distractors."""
import json,re,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.work/tools'))
from pypinyin import pinyin
from pypinyin.contrib.tone_convert import to_tone3

def data(key):return json.loads((ROOT/'content'/(key+'.json')).read_text('utf8'))
pack=data('courses')
files=data('narration')
tones=data('mandarin')

def line(url):return files[url.split('/')[-1]]['text']

def test_character_tasks():
    checked=Counter()
    for q in pack['items'].values():
        if not q['lesson'].startswith('c'):continue
        tag=q['skill']
        if tag=='字音辨读':
            word,ch=re.findall('“([^”]+)”',q['prompt'])
            assert ch in word
            assert q['answer'] in pinyin(ch,heteronym=True)[0],(word,ch,q['answer'])
            assert line(q['hintSound'])==word
            expected=to_tone3(q['answer']).replace('ü','v')
            assert any(c==ch and t==expected for c,t in zip(word,tones[word].split())),(word,q['answer'])
            assert expected not in tones[line(q['readQuestion'])].split() or line(q['readQuestion']).startswith('看看屏幕上的词')
        elif tag=='字形辨析':
            assert q['prompt'].count('（　）')==1
            full=q['prompt'].replace('（　）',q['answer'])
            assert line(q['hintSound']) in full
            assert q['hintArt']==dict(type='startHanzi',values=[q['answer']])
        elif tag=='语境选词':
            full=q.get('body',q['prompt']).replace('（　）',q['answer'])
            if q.get('hintSound'):assert full==line(q['hintSound']),(q,full)
            assert q['answer'] in q['why']
        else:continue
        checked[tag]+=1
    assert len(checked)==3 and set(checked.values())=={251},checked

# Each pair identifies one concept. Only a small number of pictures have
# different names or show a verb related to the word on the card.
CONCEPTS="""
aunt 阿姨|uncle 叔叔|cousin 表亲|dad 爸爸|rabbit 兔子|cat 猫|dog 狗|hamster 仓鼠
giraffe 长颈鹿|bear 熊|monkey 猴子|tiger 老虎|apple 苹果|pumpkin 南瓜|pear 梨|potato 土豆
orange 橙子|juice 果汁|tart 蛋挞|sandwich 三明治|cupcake 纸杯蛋糕|yogurt 酸奶
read 读书|write 写字|sing 唱歌|draw 画画|school 学校|desk 书桌|chair 椅子|door 门|window 窗户|table 桌子
doctor 医生|teacher 老师|cook 厨师|nurse 护士|farmer 农民|worker 工人
sofa 沙发|basket 篮子|vase 花瓶|under 在下面|behind 在后面|on 在上面
rice 米饭|fish 鱼肉|broccoli 西兰花|soup 汤|noodles 面条|meat 肉
PE 体育课|Maths 数学课|Chinese 语文课|English 英语课|Art 美术课|Music 音乐课
eye 眼睛|nose 鼻子|mouth 嘴巴|ear 耳朵|hair 头发|face 脸|friend 朋友|eyes 一双眼睛
skip 跳绳|skate 滑冰|swim 游泳|ride a bike 骑自行车
dress 连衣裙|skirt 半身裙|shorts 短裤|T-shirt T恤衫|hat 帽子|blouse 女式衬衫
summer 夏天|beach 沙滩|pool 游泳池|watermelon 西瓜|ice cream 冰激凌|orange juice 橙汁
push 推挤|queue up 排队|talk 说话|shout 大喊
"""
def test_picture_sounds():
    word={ch:en for row in CONCEPTS.strip().splitlines() for en,ch in (t.rsplit(' ',1) for t in row.split('|'))}
    icons={'cousin':'child','friend':'child','eyes':'eye','Art':'draw','Music':'sing','ride a bike':'bike',
           'T-shirt':'shirt','ice cream':'icecream','orange juice':'juice','queue up':'queue'}
    covered=set()
    counts=Counter()
    for q in pack['items'].values():
        if not q['lesson'].startswith('e'):continue
        for label,picture in q.get('pictures',{}).items():
            en=word[label]
            assert picture==icons.get(en,en.lower()),(label,picture)
        if q.get('listen'):
            spoken=line(q['audio'][0]['src'])
            if q.get('track') in ('sequence','listen'):
                assert q['why'].startswith(spoken) and q['audio'][0]['text']==spoken
                continue  # Both types checked in test_autumn.py
            if q.get('pictures'):
                target=q['answer']
                assert all(label in q['pictures'] for label in q['options'])
                assert q['skill'].endswith(' · '+word[target])
                matches=[o for o in q['options'] if re.search(r'\b'+re.escape(word[o])+r'(?:s|es)?\b',spoken,re.I)]
                assert matches==[target],(spoken,q['options'],target,matches)
                covered.add(word[target])
                counts['picture']+=1
            elif q.get('challenge'):
                assert q['skill']=='听懂关键信息' and q['why'].startswith(spoken)
                assert len(q['options'])==3
                counts['inference']+=1
            elif q['answer'].isascii():
                assert q['answer']==spoken
                counts['word']+=1
            else:
                assert any(a['text']==spoken and a['translation']==q['answer']
                           for i in pack['lessons'][q['lesson']]['stages']['preview'] for a in pack['items'][i]['audio'])
                counts['line']+=1
        if q.get('voices'):
            assert not q.get('listen')
            for phrase,url in q['voices'].items():assert phrase==line(url)
            counts['voiced']+=1
    print(dict(counts),len(covered),'词义')
    assert len(covered)==84
    assert counts=={'picture':228,'word':64,'line':32,'voiced':110,'inference':48}

