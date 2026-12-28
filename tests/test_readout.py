from curriculum.readout import chinese_number,instruction
from pathlib import Path
import json
import re

def test_spoken_numbers_and_times():
    for n,t in [('0','零'),('0009','九'),('10','十'),('12','十二'),('20','二十'),('100','一百'),
                ('101','一百零一'),('110','一百一十'),('1010','一千零一十'),('1003','一千零三'),
                ('2012','二千零一十二'),('9000','九千'),('9020','九千零二十'),('9999','九千九百九十九'),
                ('3.08','三点零八'),('1.20','一点二零')]:
        assert chinese_number(n)==t
    for title,expected in [('8:05 到 10:40','八点零五分到十点四十分。'),
                           ('翻到《6 千人糕》，先看一看。','翻到第六课，千人糕，先看一看。'),
                           ('22 盒分给 2 人','二十二盒分给两人。'),
                           ('2.02 米','二点零二米。'),
                           ('12:00 开始','十二点整开始。'),
                           ('□ × 4 = 12','方框乘四等于十二。'),
                           ('78 − 45 = ？','七十八减四十五等于多少？'),
                           ('15 ÷ 5 = ？','十五除以五等于多少？')]:
        assert instruction(dict(prompt=title,skill='阅读'))==expected

def test_read_without_giving_the_answer():
    root=Path(__file__).resolve().parents[1]/'content'
    read=lambda f:json.loads((root/f).read_text(encoding='utf8'))
    text=read('narration.json')
    mandarin=read('mandarin.json')
    pack=read('courses.json')
    counted=0
    for q in pack['items'].values():
        if not q.get('readQuestion'):
            assert q['audio']
            continue
        line=text[q['readQuestion'].split('/')[-1]]['text']
        counted+=1
        assert line in mandarin and not re.search(r'[A-Za-z0-9]',line)
        assert len(re.findall(r'[一-鿿]',line))==len(mandarin[line].replace('/','').split())
        assert not q.get('listen')
        if q['skill']=='字音辨读':
            assert line.startswith('看看屏幕上的词。')
        if q['skill']=='读出四位数':
            assert '四位数' in line and q['answer'] not in line
        if q['skill']=='字形辨析' and '（　）' in q['prompt']:assert '空格' in line
    assert counted>2900
    for word,phonetics in [('寒号鸟','han2 hao2 niao3'),('敕勒歌','chi4 le4 ge1'),('场景歌','chang3 jing3 ge1')]:
        found=[p for t,p in mandarin.items() if word in t]
        assert found and all(phonetics in p for p in found),(word,found)
    assert 'hang2' in mandarin['小圆片每行一样多。照着图按行数，哪一句说得对？']
    assert 'shu3' in mandarin['从九十八开始，一个一个往后数，数几下就到一百？']

