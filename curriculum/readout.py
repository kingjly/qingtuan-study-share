"""Spoken prompts for a reader who needs help. Only the question side is consulted."""
from __future__ import annotations
import re

DIGITS="零一二三四五六七八九"

def chinese_number(value):
    """Render the integers and money/length decimals used in the two books."""
    raw=str(value)
    number,dot,tail=raw.partition('.')
    n=int(number)
    if not 0<=n<10000:raise ValueError(value)
    parts=''
    zero=False
    for factor,unit in ((1000,'千'),(100,'百'),(10,'十'),(1,'')):
        d,n=divmod(n,factor)
        if not d:
            if parts:zero=True
            continue
        if zero:parts+='零'
        if not (d==1 and unit=='十' and not parts):parts+=DIGITS[d]
        parts+=unit
        zero=False
    return (parts or '零')+('点'+''.join(DIGITS[int(ch)] for ch in tail) if dot else '')

def clock(match):
    h,m=match.groups()
    return chinese_number(h)+'点'+(('零' if int(m)<10 else '')+chinese_number(m)+'分' if int(m) else '整')

# In a pronunciation test the audio must not read out the target. Mixed-language
# prompts refer to the phrase on the screen, without translating the answer.
NEUTRAL={
    '字音辨读':'看看屏幕上的词。想一想，问的是哪个字？请选出它的读音。',
    '读出四位数':'仔细看这个四位数，想想应该怎样读。选一选。',
}
MIXED={
    '同伴说“Let\'s clean up!” 你愿意一起做，怎样回答？':'看看同伴说的英文。你愿意一起做，怎样回答？',
    '朋友说 Maths is fun. 他觉得怎样？':'读读朋友说的英文。他觉得这门课怎么样？',
    '小球在桌子下面。怎样回答 Where\'s the ball?':'小球在桌子下面。怎样回答屏幕上的英文问题？',
    '哪一组的两个词都以 b 开头？':'哪一组的两个词都以题目里的字母开头？',
    '哪个词可以和 apple 放在水果一栏？':'哪个词可以和题目里的单词放在水果一栏？',
    '同学问 Can you swim? 你会，怎样回答？':'读一读同学问的英文问题。你会，怎样回答？',
    '哪个词和 dog 都是动物名？':'哪个词和题目里的单词都是动物名？',
    '“冻”和“洞”都读 dòng，哪个字常和寒冷有关？':'题里的两个字读音相同，哪个字常和寒冷有关？',
}
def instruction(q):
    if q.get('audio'):return ''
    if q.get('spokenPrompt'):return q['spokenPrompt']
    title=q['prompt']
    skill=q['skill']
    if skill in NEUTRAL:return NEUTRAL[skill]
    if title in MIXED:return MIXED[title]
    text=re.sub(r'翻到《(\d+)\s+',r'翻到第\1课，',title)
    if q.get('body'):
        text+=('' if text[-1] in '。？！' else '。')+q['body']
    text=text.replace('（　）','，空格，').replace('》《','、').replace('》或《','，或')
    text=re.sub(r'(\d+):(\d\d)',clock,text)
    text=re.sub(r'(?<=\d)-(?=\d)','到',text)
    # Say 两盒 and 两只, but keep 二十二盒, 二乘三 and 二点零二 intact.
    text=re.sub(r'(?<![\d.:])2(?=\s*[个米盒枝张颗本拃只朵块捆排束摞格人倍元角])','两',text)
    text=re.sub(r'\d+(?:\.\d+)?',lambda m:chinese_number(m[0]),text)
    text=text.translate(str.maketrans({'×':'乘','÷':'除以','−':'减','－':'减','+':'加','＋':'加','□':'方框','=':'等于',
                                     '“':None,'”':None,'《':None,'》':None,'·':'，','…':'，','（':'，','）':'，'}))
    text=''.join(text.split()).replace('等于？','等于多少？')
    text=re.sub('，+([。？！，、])',r'\1',text)
    text=re.sub('([。？！，、])，+',r'\1',text).strip('，')
    if text[-1] not in '。？！':text+='。'
    assert re.fullmatch('[一-鿿，。？！、]+',text),(text,title)
    return text

