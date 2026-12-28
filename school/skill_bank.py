"""Curated cross-lesson index. Keep course IDs intact and synthetic prompts out of course totals."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import re
import unicodedata as ud

TOPICS = {
    "sound": ("c", "拼音", "听清发音，自己拼一拼"),
    "chars": ("c", "识字", "认字形，辨读音"),
    "write": ("c", "默写", "先写在纸上，再核对"),
    "phrase": ("c", "词句", "选词、排句和仿写"),
    "read": ("c", "阅读", "找到原文里的线索"),
    "times": ("m", "乘法", "口诀、填空和列式"),
    "divide": ("m", "除法", "分一分，用口诀求商"),
    "calc": ("m", "计算", "进位、退位与验算"),
    "story": ("m", "应用题", "找条件，想清楚求什么"),
    "logic": ("m", "思维拓展", "图形、方向和规律"),
    "listen": ("e", "听力", "听单词、短句和线索"),
    "vocab": ("e", "单词", "看图认词，再自己说"),
    "say": ("e", "口语", "跟读后，试试自己说"),
    "dialog": ("e", "句型", "连词成句，选一选答语"),
}

def identity(*parts):
    return sha256('\x1f'.join(map(str,parts)).encode('utf8')).hexdigest()[:24]

def plain(s):
    return ''.join(c for c in ud.normalize("NFD",s) if c not in "\u0301\u0300\u0304\u030c")

@dataclass(slots=True)
class Card:
    q:dict
    topic:str
    lane:str
    label:str
    target:str
    form:str
    face:str
    table:int
    deep:bool

    @property
    def id(self):return self.q['id']
    @property
    def lesson(self):return self.q['lesson']

class Bank:
    def __init__(self,study):
        self.s=study
        self.cards={}
        self.topics=defaultdict(list)
        self.targets=defaultdict(list)
        self.lanes={k:[] for k in TOPICS}
        self.sounds={}
        self.sheets={}
        for q in study.items.values():
            self.index(q)
        self.facts()
        self.literacy()
        self.english()
        self.extras()
        self.focused_prompts()
        self.alternatives()
        self.more_probes()
        self.lanes['write'].append('老师听写单')

    def add(self,q,topic,lane,label='',key='',table=0,deep=None,form='',face='',dynamic=False):
        label=label or q['skill'].split(' · ')[0]
        form=form or q['kind']
        target=identity(topic,lane,key or label,form)
        face=face or identity(q['prompt'],q.get('body',''),q.get('art',''),
                             [a['src'] for a in q.get('audio',[])],q.get('fields',''),q.get('wordPicture',''),
                             label if q.get('wordPicture') or lane=='整体认读音节' else '',sorted(q.get('options',[])))
        card=Card(q,topic,lane,label,target,form,face,table,bool(q.get('challenge')) if deep is None else deep)
        if not dynamic:
            if card.id in self.cards:return self.cards[card.id]
            self.cards[card.id]=card
            self.topics[topic].append(card)
            self.targets[target].append(card)
            if lane not in self.lanes[topic]:self.lanes[topic].append(lane)
        return card

    def make(self,lesson,topic,lane,label,prompt,why,*,answer=None,hints=(),options=None,deep=False,
             key='',table=0,form='',audio=None,face='',dynamic=False,**attrs):
        kind='open' if answer is None else 'choice' if options else 'number'
        item='sp'+identity(lesson,topic,lane,label,prompt,answer,attrs.get('body'),key,face)
        q=dict(id=item,lesson=lesson,kind=kind,skill=lane,prompt=prompt,why=why,audio=audio or [],
               point='sp'+identity(topic,lane,key or label,kind),challenge=deep,**attrs)
        if answer is not None:
            q.update(answer=str(answer),hints=list(hints))
            if options:q['options']=sorted(set(options),key=lambda v:identity(item,v))
        else:q['selfRate']=True
        return self.add(q,topic,lane,label,key,table,deep,form,face,dynamic)

    def index(self,q):
        lesson=q['lesson']
        skill=q['skill']
        sub=lesson[0]
        k=skill.split(' · ')[0]
        p=q['prompt']
        def use(topic,lane,label='',**kwargs):
            return self.add(q,topic,lane,label or k,**kwargs)
        if sub=='c':
            if k=='字音辨读':
                pieces=re.findall('“(.*?)”',p)
                lane='声调' if len({plain(x) for x in q['options']})==1 else '声韵辨读'
                return use('sound',lane,' · '.join(pieces[:2]) or k)
            if k=='语境辨音':return use('chars','多音字',key=q['point'])
            if k in ('部首查字','按偏旁选字'):return use('chars','偏旁与部首',key=q['point'])
            if k=='字形辨析':return use('chars','形近字',q['answer'])
            if k in ('短文推理','阅读与依据','阅读理解'):return use('read','找依据' if k=='阅读与依据' else '短文推理',key=q['point'])
            if k in ('语境选词','词句运用','句子排序','表达顺序'):
                return use('phrase','句子排序' if q['kind']=='order' else '语境选词',key=q['point'])
        if sub=='m' and 'answer' in q:
            direct=re.fullmatch(r'(\d+) ([×÷]) (\d+) = ？',p)
            missing=re.fullmatch(r'□ × (\d+) = (\d+)，方框里填几？',p)
            if direct and lesson[:2]=='ma':
                a,op,b=direct.groups()
                a,b=int(a),int(b)
                if op=='×' and max(a,b)<=9:
                    i,j=sorted((a,b))
                    return use('times','口诀求积',f'{i} × {j}',table=j,face=f'{a}x{b}')
                if op=='÷' and a%b==0 and max(a//b,b)<=9:
                    return use('divide','口诀求商',f'{a} ÷ {b}',table=max(a//b,b),face=f'{a}/{b}')
            if k=='补全乘法算式' and not missing and p.startswith('5 × □ = 25'):
                return use('times','补因数','□ × 5 ＝ 25',table=5,face='5x?=25')
            if k=='7 的乘法口诀' and '蜡笔' in p:
                return use('times','口诀求积','3 × 7',table=7,deep=True)
            if '口诀求商' in k and '松果平均' in p:
                a,b=map(int,re.findall(r'\d+',p)[:2])
                return use('divide','口诀求商',f'{a} ÷ {b}',table=max(b,a//b),deep=True)
            if missing:
                b,v=map(int,missing.groups())
                return use('times','补因数',f'□ × {b} ＝ {v}',table=max(b,v//b),face=f'?x{b}={v}')
            if '两位数乘一位数' in k:return use('times','两位数乘一位数',key=q['point'])
            if '两位数除以一位数' in k:return use('divide','两位数除以一位数',key=q['point'])
            if re.search('余数|有余',skill):return use('divide','有余数除法',key=q['point'])
            if re.search('平均分|每份的数量|除法算式|除法的|求商|除法含义',k):return use('divide','平均分与列式',key=q['point'])
            if re.search('乘法|几个几|相同加数|相同几份|乘法口诀',k):
                return use('times','看图与列式',key=q['point'])
            if re.search('七巧板|图形|拼图|方向|分类|图案|规律|平移|旋转|对称|方位|数据',k):
                lane='方向' if '方向' in k else '分类与数据' if re.search('分类|数据',k) else '图形与拼图'
                return use('logic',lane,key=q['point'])
            if re.search('进位|退位|加法|减法|连加|连减|口算|估算|笔算|数位|近似|连算|验算|位数|组成|读数|写数',k):
                lane='减法' if re.search('减|退位',k) else '加法' if re.search('加|进位',k) else '数与运算'
                return use('calc',lane,key=q['point'])
            if re.search('元|角|分币|找钱|购物|付款|买卖|人民币',k):lane='购物'
            elif re.search('尺|长|厘米|米和|钟|时间|时刻|秒',k):lane='长度与时间'
            elif '倍' in k:lane='倍数关系'
            else:lane='数量关系'
            return use('story',lane,key=q['point'])
        if sub=='e':
            if k=='听辨':
                label=skill.split(' · ')[-1]
                return use('listen','听词选图' if '那张图' in p else '听句找词',label)
            if k in ('听懂关键信息','短句听辨','听音排图'):
                return use('listen',k,key=q['point'])
            if k=='按音找词':return use('vocab','听音辨词',q['answer'])
            if k in ('开口对话','生活口语','节奏表演'):return use('say','情景对话',key=q['point'])
            if 'answer' in q:
                return use('dialog','连词成句' if q['kind']=='order' else '情景问答',key=q['point'])


    def facts(self):
        """Bind each fact to the first lesson that teaches it, including reverse expressions."""
        units=['','一','二','三','四','五','六','七','八','九']
        for j in range(1,10):
            lesson=self.s.bycode[{5:'ma0104',6:'ma0105',7:'ma0401',8:'ma0403',9:'ma0405'}.get(j,'ma0106')]
            division=self.s.bycode[{7:'ma0402',8:'ma0403',9:'ma0405'}.get(j,'ma0204')]
            for i in range(1,j+1):
                v=i*j
                label=f'{i} × {j}'
                hint=(f'每行 {j} 个，摆 {i} 行。',f'先算 {i-1} 行，再加一行 {j} 个。' if i>1 else f'只有一行，数数这一行有几个。')
                why=f'{i} 个 {j} 合起来是 {v}。{i} × {j} ＝ {v}。'
                for a,b in sorted({(i,j),(j,i)}):
                    self.make(lesson,'times','口诀求积',label,f'{a} × {b} = ？',why,answer=v,table=j,
                              hints=hint,hintArt=dict(type='array',values=[i,j]),face=f'{a}x{b}')
                    sign=f'□ × {b} ＝ {v}'
                    h=(f'把 {b} 看成一组。',f'从 {b} 开始，每次加 {b}，加到 {v} 是几组？')
                    self.make(lesson,'times','补因数',sign,f'□ × {b} = {v}，方框里填几？',why,answer=a,
                              hints=h,table=j,face=f'?x{b}={v}')
                    self.make(lesson,'times','补因数',sign,f'{v} ＝ {b} × □，方框里填几？',why,answer=a,
                              hints=h,table=j,face=f'{v}={b}x?')
                    self.make(lesson,'times','补因数',sign,f'{b} × □ ＝ {v}，再加一个 {b} 就是 {v+b}。□ 里填几？',why,answer=a,
                              hints=h,table=j,deep=True)
                    self.make(lesson,'times','补因数',sign,f'同样多的 {b} 袋糖共有 {v} 颗，□ × {b} ＝ {v}。每袋有几颗？',
                              why,answer=a,hints=h,table=j,deep=True)
                    dh=(f'想一想，{b} 乘几等于 {v}？',f'可以把 {v} 个点每 {b} 个圈一圈，数一数有几圈。')
                    reason=f'{a} × {b} ＝ {v}，所以 {v} ÷ {b} ＝ {a}。'
                    self.make(division,'divide','口诀求商',f'{v} ÷ {b}',f'{v} ÷ {b} = ？',reason,answer=a,table=j,hints=dh,face=f'{v}/{b}')
                    self.make(division,'divide','口诀求商',f'{v} ÷ {b}',f'被除数是 {v}，除数是 {b}，商是多少？',reason,answer=a,table=j,hints=dh)
                    self.make(division,'divide','口诀求商',f'{v} ÷ {b}',f'把 {v} 张书签平均分给 {b} 人，每人有几张？',reason,answer=a,table=j,hints=dh,deep=True)
                    self.make(division,'divide','口诀求商',f'{v} ÷ {b}',f'有 {v} 张卡片，每 {b} 张装一袋。一共可以装满几袋？',
                              reason,answer=a,table=j,hints=dh,deep=True)
                self.make(lesson,'times','口诀求积',label,f'背一背口诀，{units[i]}{units[j]}得多少？',why,answer=v,hints=hint,table=j)
                self.make(lesson,'times','口诀求积',label,f'有 {i} 袋弹珠，每袋 {j} 颗。合起来有几颗？',why,answer=v,hints=hint,table=j,deep=True)
                self.make(lesson,'times','口诀求积',label,f'每排放 {i} 本书，放了 {j} 排。一共放了几本？',why,answer=v,
                          hints=(f'每排一样多，想 {j} 个 {i}。','先列出乘法算式，再用口诀算。'),table=j,deep=True)
                self.make(lesson,'times','看图与列式',f'{i} 行，每行 {j} 个','看图，把相同的几组写成乘法。',why,
                          answer=f'{i} × {j}',options=[f'{i} × {j}',f'{i+1} × {j}',f'{i} × {j+1}'],
                          hints=('先数有几行。','再数每行有几个，别把行数多算一行。'),table=j,art=dict(type='array',values=[i,j]))
                self.make(lesson,'times','看图与列式',f'{i} 行，每行 {j} 个',
                         f'把 {i} 排棋子摆在桌上，每排 {j} 颗。哪个乘法算式能算出总数？',why,
                         answer=f'{i} × {j}',options=[f'{i} × {j}',f'{i} × {j+2}',f'{i+2} × {j}'],
                         hints=('先找排数。','再找每排的数量。'),table=j)
                if j>=5 and i>=2:
                    self.make(lesson,'story','分步解决',f'先求总数再减 · {j} 的口诀',
                         f'小雨买了 {i} 盒贴纸，每盒 {j} 张，送给同桌 {j-1} 张。还剩几张？',
                         f'先算共有 {i} × {j} ＝ {v} 张，再算 {v} − {j-1} ＝ {v-j+1} 张。',answer=v-j+1,
                         hints=('送走之前有几张？先用乘法求总数。',f'一共有 {v} 张，再减去送出的 {j-1} 张。'),deep=True)

    def literacy(self):
        for book,groups in self.s.pack['characters'].items():
            for group in groups:
                lesson=self.s.bycode[max(group['codes'])]
                for kind,lane in [('read','看字认读'),('poly','多音字')]:
                    for ch,py in group[kind].items():
                        if kind=='poly':continue  # Use contextual items below.
                        self.make(lesson,'chars',lane,ch,f'读一读这个字：{ch}',f'{ch} 读 {py}。'+
                                  ('本课也要会写。' if ch in group['write'] else '本课先把字读准。'),
                                  form='read',key=ch+py)
                for ch,py in group['write'].items():
                    cue=group['cues'].get(ch,'')
                    self.make(lesson,'write','看拼音写字',ch,'在纸上写出空格里的字。',f'{ch}　{py}　{cue}',
                              body=py+'　'+cue.replace(ch,'□'),form='write',checkText=ch,
                              audio=[dict(lang='zh',src=group['examples'][cue])] if cue else [])
                for word,py in group['words'].items():
                    src=group['sounds'][word]
                    self.sounds[word]=src
                    self.make(lesson,'write','词语听写',word,'听一听，把词语写在纸上。',word+'　'+py,
                              listen=True,audio=[dict(lang='zh',src=src)],form='dictate',checkText=word)
                    self.make(lesson,'write','看拼音写词',word,'看拼音，写出这个词语。',word+'　'+py,body=py,form='write',
                              solutionClip=dict(lang='zh',src=src),checkText=word)
                    self.make(lesson,'sound','自己拼读',word,'试着自己拼出来，再听一听。',word+'　'+py,
                              body=py,form='speak',solutionClip=dict(lang='zh',src=src))
                    if len(py.split())!=len(word):continue
                    for pos,syllable in enumerate(py.split()):
                        sound=plain(syllable)
                        def hear(lane,other,unit,guide):
                            place=f'第 {pos+1} 个音节'
                            label=f'{word} · {word[pos]}'
                            self.make(lesson,'sound',lane,label,f'听词语，选出{place}。',f'“{word}”读 {py}。{place}是 {syllable}。',
                                      answer=syllable,options=[syllable,other],listen=True,audio=[dict(src=src,lang='zh',text=word)],
                                      hints=(guide,f'再听“{word}”，只听{place}。'),key=unit,face=word+str(pos))
                        for a,b in [('z','zh'),('c','ch'),('s','sh')]:
                            if not sound.startswith(a):continue
                            old,new=(b,a) if sound.startswith(b) else (a,b)
                            base=sound[len(old):]
                            if base in ('a','ai','an','ang','ao','en','eng','i','ong','ou','u','uan','ui','un','uo'):
                                if a=='s' and base=='ong':continue
                                hear('平翘舌',new+syllable[len(old):],a+'/'+b,'注意开头，读翘舌音时舌尖轻轻翘起。')
                        for nasal in ('an','en','in'):
                            if sound.endswith(nasal) or sound.endswith(nasal+'g'):
                                other=syllable[:-1] if sound.endswith('g') else syllable+'g'
                                if plain(other) in VALID:
                                    hear('前后鼻音',other,nasal+'/'+nasal+'g','注意结尾。前鼻音舌尖抵上齿龈，后鼻音舌根抬起。')
                        if sound in WHOLE:
                            choices=[sound]+(['qi','mi'] if sound not in ('qi','mi') else ['ha','mo'])
                            self.make(lesson,'sound','整体认读音节',sound,'哪一个是整体认读音节？',
                               f'{sound} 可以整体认读，例如“{word}”中的“{word[pos]}”。',answer=sound,options=choices,key=sound,face=sound,
                               hints=('找一找可以直接读出来的音节。',f'想一想“{word}”中的第 {pos+1} 个音节。'))
        # Practise initial/final discrimination separately from tone.
        for book in ('ca','cb'):
            lesson=next(l for l in self.s.lessons if l.startswith(book))
            for term,syllable,initial,final in [('妈','mā','m','a'),('家','jiā','j','ia'),('天','tiān','t','ian'),('星','xīng','x','ing'),
                         ('风','fēng','f','eng'),('书','shū','sh','u'),('船','chuán','ch','uan'),('自','zì','z','i'),
                         ('小','xiǎo','x','iao'),('秋','qiū','q','iu'),('春','chūn','ch','un')]:
                for ask,sol,other in [('声母',initial,['b','d','s','zh']),('韵母',final,['ao','in','an','ou'])]:
                    opts=[sol]+[o for o in other if o!=sol][:3]
                    self.make(lesson,'sound','声母和韵母',syllable+' · '+ask,f'“{term}”的音节是 {syllable}，{ask}是什么？',
                       f'{syllable} 的声母是 {initial}，韵母是 {final}。',answer=sol,options=opts,
                       hints=('先慢慢读这个音节。','把声母和韵母分开，再去掉声调符号。'))


    def english(self):
        seen=set()
        dictionaries=defaultdict(dict)
        for q in self.s.items.values():
            if q['skill'].startswith('听辨 · ') and '那张图' in q['prompt']:
                dictionaries[q['lesson']][q['skill'].split(' · ')[-1]]=q['answer']
        for q in self.s.items.values():
            if q['lesson'][0]!='e':continue
            if q['skill'].startswith('听辨 · ') and q.get('pictures') and '那张图' in q['prompt']:
                label=q['skill'].split(' · ')[-1]
                meaning=q['answer']
                source=q['audio'][0]
                self.make(q['lesson'],'vocab','看图说词',label,'看图，用英语说出它的名字。',label+'　'+meaning,
                    form='speak',wordPicture=q['pictures'][meaning],solutionClip=source)
                translations=dictionaries[q['lesson']]
                if len(translations)>=3:
                    opts=[label]+[w for w in translations if w!=label][:2]
                    self.make(q['lesson'],'vocab','看图认词',label,'这张图对应哪个英文单词？',label+'　'+meaning,
                        answer=label,options=opts,wordPicture=q['pictures'][meaning],
                        hints=('先试着说出图里的东西。','再看看几个单词的开头，找一找熟悉的那个。'),hintSound=source['src'])
            if q['kind']!='speak':continue
            for a in q.get('audio',[]):
                if a['lang']!='en' or not a.get('text'):continue
                label=a['text']
                lane='单词跟读' if q['skill'] in ('单词跟读','随身词卡') else '节奏跟读' if '节奏' in q['skill'] else '句子跟读'
                token=(q['lesson'],lane,label)
                if token in seen:continue
                seen.add(token)
                self.make(q['lesson'],'say',lane,label,'先听示范，跟读后再自己说一遍。',label+'　'+a.get('translation',''),
                          form='speak',audio=[a],deep=lane!='单词跟读')

    def extras(self):
        for book in ('ca','cb'):
            ref=next(l for l in self.s.lessons if l.startswith(book))
            for a,b,first,second in [('晴','情','天□了','心□好'),('园','圆','花□里','画一个□圈'),
                  ('坐','座','请□下','这□山'),('做','作','□家务','写□业'),('带','戴','□上水壶','□上帽子'),
                  ('在','再','我□家','明天□见'),('进','近','走□去','离得很□'),('工','公','□人','□园')]:
                for ch,p in [(a,first),(b,second)]:
                    self.make(ref,'chars','同音字',ch,'选哪个字放进方框？',p.replace('□',ch)+'，这里用“'+ch+'”。',
                              body=p,answer=ch,options=[a,b],hints=('先把词读完整。','想想这句话表达的意思。'))
            for noun,answer in [('船','艘'),('风','阵'),('桥','座'),('铅笔','支'),('马','匹'),('树','棵'),('书','本'),('鱼','条'),('稻田','块'),('大雁','只')]:
                self.make(ref,'phrase','量词',answer+' · '+noun,'一（　）'+noun,'一'+answer+noun+'。',answer=answer,
                          options=[answer]+[s for s in '棵支辆本匹' if s!=answer][:2],hints=('读读名词，想想它的样子。','把每个量词放进去读一读。'))
            for a,b,c in [('高兴','开心','难过'),('美丽','好看','丑陋'),('仔细','认真','粗心'),('安静','宁静','吵闹'),('温暖','暖和','寒冷'),('飞快','迅速','缓慢')]:
                for rel,answer in [('近义词',b),('反义词',c)]:
                    self.make(ref,'phrase','近反义词',a+' · '+rel,f'找出“{a}”的{rel}。',f'“{a}”的{rel}是“{answer}”。',
                              answer=answer,options=[b,c],hints=('先想一想这个词的意思。','近义词意思相近，反义词意思相反。'))
            for clause,end in [('小鸟飞回来了','。'),('你看见过彩虹吗','？'),('多么美丽的夜空啊','！'),('明天几点出发','？'),('花园里有三棵树','。'),('快看，好大的雪啊','！')]:
                self.make(ref,'phrase','标点',end,'这句话的末尾用什么标点？',clause+end,
                     body=clause+'（　）',answer=end,options=['。','！','？'],hints=('读一读，注意句子的语气。','想想是在问问题、表达感叹，还是说明一件事。'))
            for pattern in ('一边……一边……','像……一样……','有的……有的……','如果……就……','先……再……最后……'):
                self.make(ref,'phrase','仿写与造句',pattern,'用下面的句式说一句话，再写下来。','读给家人听。检查句子是否通顺，词语是否都用上了，最后补上标点。',body=pattern,deep=True,form='express')
            for story,question,answer,others,proof in [
                ('夜里下过雨。清早，小林把湿漉漉的长椅擦干，才请奶奶坐下。','小林请奶奶坐下之前做了什么？','擦干长椅',['回家拿伞','给花浇水'],'先擦干，再请奶奶坐下。'),
                ('松鼠把松果藏进树洞，又用落叶盖住洞口。过冬的食物准备好了。','哪件事发生在藏松果之后？','盖住洞口',['寻找树洞','摘下松果'],'“又”告诉我们，第二步是盖住洞口。'),
                ('小鱼把尾巴一摆，游进水草里。白鹭伸长脖子找了半天，只看见一片水草。','白鹭为什么找不到小鱼？','小鱼藏在水草里',['白鹭飞走了','池塘干了'],'“游进水草里”和“只看见一片水草”能连起来解释原因。'),
                ('早上，院里的雪上留下细细的脚印。小雨沿着脚印走，在墙角看见一只麻雀正低头啄米。','脚印最可能是谁留下的？','麻雀',['大象','小雨'],'脚印细小，尽头又有麻雀。'),
                ('小禾把一盆豆苗放在窗边。过了几天，豆苗都朝着窗外弯了腰。她把花盆转了个方向，又等了几天。','小禾转动花盆后最想观察什么？','豆苗会朝哪里长',['花盆有多重','窗外有几棵树'],'她看到豆苗朝窗外生长，转动花盆可以继续观察朝向。')]:
                self.make(ref,'read','提取信息',question,question,proof,body=story,answer=answer,options=[answer,*others],
                          hints=('在短文里找问题中的人或物。','把前后的两句话连起来读。'))
                self.make(ref,'read','说出依据',question,question+' 找出依据，说说你的理由。',answer+'。'+proof,
                          body=story,deep=True,form='explain')
        for book in ('ma','mb'):
            ref=next(l for l in self.s.lessons if l.startswith(book))
            for n in range(1,10):
                step=n+1
                self.make(ref,'logic','找规律',f'相邻差 {step}','找规律，方框里填几？',
                          f'每次加 {step}，所以下一个数是 {n+step*4}。',
                          body='，'.join(str(n+step*i) for i in range(4))+'，□',answer=n+step*4,
                          hints=('先比前后两个数。','看看每次增加的数是否一样。'))
                self.make(ref,'logic','找规律',f'相邻差 {step}','找出规律，填上空缺的数。',
                          f'每次加 {step}。从 {n+1} 开始加两次，得到 {n+1+step*2}。',
                          body=f'{n+1}，{n+1+step}，□，{n+1+step*3}，{n+1+step*4}',answer=n+1+step*2,
                          hints=('先看前两个数相差多少。','再用后两个数验证规律。'))
                self.make(ref,'logic','找规律','交替变化','找规律，方框里填几？',
                          f'轮流加 2、加 {step+1}，下一步要加 2。',deep=True,
                          body='，'.join(str(n+i) for i in (0,2,3+step,5+step,6+2*step))+'，□',
                          answer=n+8+2*step,hints=('相邻两个数的差有变化。','把每次加的数写下来，找反复出现的规律。'))
        for v in range(12,50,3):
            for b in (3,4,5):
                if v%b==0:continue
                a,r=divmod(v,b)
                if a>9:continue
                ref=self.s.bycode['ma0901']
                self.make(ref,'divide','有余数除法','剩下的数量',f'{v} 个梨，每袋放 {b} 个，装满几袋后还剩几个梨？请填剩下的个数。',
                          f'{v} ÷ {b} ＝ {a}（袋）……{r}（个）。余数小于 {b}。',answer=r,
                          hints=('先找能装满几袋。',f'装进袋里的梨有 {a} × {b} 个。'))
                self.make(ref,'story','分步解决','多余的也要装',f'每辆车最多坐 {b} 人，{v} 人全部坐车，至少要几辆车？',
                          f'{v} ÷ {b} ＝ {a}……{r}。剩下的 {r} 人还要一辆车，共 {a+1} 辆。',answer=a+1,deep=True,
                          hints=('所有人都要坐上车。',f'{a} 辆车坐满后，还有人没上车吗？'))

    def focused_prompts(self):
        for book in ('ca','cb'):
            ref=next(k for k in self.s.lessons if k.startswith(book))
            for verb,nouns in [('穿',('衣服','外套','鞋子')),('戴',('手套','帽子','围巾')),('擦',('桌子','黑板','窗户')),('踢',('足球','毽子','皮球')),('浇',('花','菜苗','小树'))]:
                for noun in nouns:
                    self.make(ref,'phrase','词语搭配',verb+' · 动词','选一个合适的动词。',f'可以说“{verb}{noun}”。',
                              body=f'（　）{noun}',answer=verb,options=[verb]+[v for v in ('穿','戴','浇','踢','擦') if v!=verb and {v,verb}!={'穿','戴'}][:2],
                              hints=('先想一想，平时会对它做什么？','把每个动词放进括号里读读看。'))
        for i in range(1,10):
            for code,base in [('ma0704',0),('mb0907',300)]:
                a=base+20+i+10*(i%3)
                for lane,op,left,right in [('进位加','＋',a,20-i+i//2),
                                           ('退位减','－',base+60+i%4,10+10*(i%3)+5+i%5)]:
                    res=left+right if op=='＋' else left-right
                    ref=self.s.bycode[('ma0703' if not base else 'mb0903') if op=='＋' else code]
                    method='个位满十，向十位进一。' if op=='＋' else '个位不够减，从十位退一当十。'
                    self.make(ref,'calc',lane,('三位数' if base else '两位数')+' · '+lane,
                              f'{left} {op} {right} ＝ □',f'{method}{left} {op} {right} ＝ {res}。',answer=res,
                              hints=('先算个位。',method))
                    self.make(ref,'calc','逆推与验算',lane+' · 求缺数',f'{left} {op} □ ＝ {res}，方框里填几？',
                              f'把 {right} 填回去，{left} {op} {right} ＝ {res}。',answer=right,deep=True,
                              hints=('想一想哪两个数已知。','用和减去已知的加数。' if op=='＋' else '用被减数减去差。'))
            first=15+i
            self.make(self.s.bycode['ma0704'],'calc','连算','先加后减',f'{first} ＋ 28 － {10+2*i} ＝ □',
                      f'先算出 {first+28}，再减 {10+2*i}，得 {33-i}。',answer=33-i,
                      hints=('从左往右算。',f'把第一步得到的 {first+28} 写下来，再减。'),deep=True)
        for code,label,dialogs in [
            ('ea0401','近处的物品',[('What are these?','They are apples.','它们是苹果。'),('What are these?','They are pumpkins.','它们是南瓜。')]),
            ('ea0601','接受邀请',[('Have some juice, please!','Thank you.','接受果汁，并道谢。'),('Have an apple, please!','Thank you.','接受苹果，并道谢。')]),
            ('eb0101','物品的位置',[("Where is Kitty?",'Under the desk.','小猫在桌子下面。'),("Where is Kitty?",'On the chair.','小猫在椅子上。')]),
            ('eb0601','询问价格',[('How much is it?','Ten yuan.','它十元。'),('How much is it?','Six yuan.','它六元。')])]:
            for ask,answer,meaning in dialogs:
                self.make(self.s.bycode[code],'dialog','补全对话',label,'选一句话补全对话。',
                          ask+'　'+answer+'　'+meaning,body=meaning+'\nA　'+ask+'\nB　______',answer=answer,
                          options=[answer,*{'ea0401':['It is a cat.','They are pears.'],'ea0601':['No, thanks.','I have a rabbit.'],
                              'eb0101':['In the box.','It is a cat.'],'eb0601':['Two yuan.','Here you are.']}[code]],
                          hints=('先读情景，再读问句。','看看回答是否和中文情景一致。'))

    def alternatives(self):
        # A different format or a new set of distractors, never a reshuffle of one question.
        for v in list(self.cards.values()):
            q=v.q
            new=None
            if v.lane in ('声调','声韵辨读') and q.get('hintSound'):
                new={**q,'prompt':'听词语，选择“'+v.label.split(' · ')[-1]+'”在词中的读音。',
                     'audio':[dict(lang='zh',src=q['hintSound'])],'listen':True}
                new.pop('body',None)
                new.pop('readQuestion',None)
            elif v.lane=='形近字' and q.get('hintSound'):
                new={**q,'prompt':'听一听，选出词语中缺的那个字。','body':q['prompt'],
                     'audio':[dict(lang='zh',src=q['hintSound'])],'listen':True}
                new.pop('readQuestion',None)
            elif v.lane in ('听词选图','听句找词') and q.get('pictures'):
                choices=list(q['pictures'])
                if len(choices)>len(q['options']):
                    new={**q,'prompt':'仔细听，从更多图片里找出听到的词。','options':sorted(choices,key=lambda x:identity(v.id,x))}
            elif v.lane in ('平翘舌','前后鼻音'):
                pieces=v.label.split(' · ')
                if len(pieces)==2:
                    ask='声母' if v.lane=='平翘舌' else '韵母'
                    def part(syllable):
                        onset=re.match(r'^(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?',plain(syllable)).group()
                        return onset if ask=='声母' else plain(syllable)[len(onset):]
                    choices=[part(x) for x in q['options']]
                    if not all(choices) or len(set(choices))<2:continue
                    new={**q,'prompt':q['prompt'][:-1]+'的'+ask+'。','answer':part(q['answer']),
                         'options':choices,'why':q['why']+'它的'+ask+'是 '+part(q['answer'])+'。'}
            elif v.lane=='看图认词':
                words=[k.label for k in self.topics['vocab'] if k.lane=='看图说词' and k.lesson==v.lesson]
                if len(set(words))>3:
                    new={**q,'prompt':'看图，找出正确的单词。','options':sorted(set(words),key=lambda x:identity(v.id,x))}
            elif v.lane=='看图说词':
                self.make(v.lesson,'vocab','看图说词',v.label,'先说出图中的英文单词，再用它说一句话。',
                          q['why']+'。听示范，检查单词读音，再请家人听你说的句子。',form='speak',deep=True,
                          wordPicture=q['wordPicture'],solutionClip=q['solutionClip'])
            elif v.lane=='词语听写':
                self.make(v.lesson,'write','词语听写',v.label,'听写词语，再用这个词写一句话。',q['why']+'。先逐字核对，再读一遍自己的句子。',
                          form='dictate',deep=True,listen=True,audio=q['audio'],checkText=v.label)
            if new is not None:
                new.update(id='sp'+identity(v.id,'variant'),challenge=True,skill=v.lane)
                if v.lane in ('平翘舌','前后鼻音'):new['skill']=v.lane
                alt=self.add(new,v.topic,v.lane,v.label,form=v.form,face=identity(v.face,'variant'),deep=True)
                if alt.target!=v.target:
                    self.targets[alt.target].remove(alt)
                    alt.target=v.target
                    self.targets[v.target].append(alt)

    def more_probes(self):
        """A second cue or context for a precise target. Don't promote on a shuffled answer list."""
        for v in list(self.cards.values()):
            q=v.q
            if q['kind']!='choice' or any(w.face!=v.face and (not v.deep or w.deep)
                      and w.lesson<=v.lesson for w in self.targets[v.target]):continue
            new=None
            label=v.label
            if v.lane in ('声调','声韵辨读') and q.get('hintSound'):
                term,char=label.split(' · ')
                opts=q['options']
                new={**q,'prompt':f'听一听，选出“{term}”中第 {term.index(char)+1} 个字的拼音。',
                     'body':'先小声读一遍，再检查声调。','options':opts}
            elif v.lane=='形近字' and q.get('hintSound'):
                body=q.get('body') or q['prompt']
                new={**q,'prompt':'把字放回句子里读一读，哪个字合适？','body':body}
                new.pop('audio',None)
                new.update(listen=False,audio=[])
            elif v.lane in ('听词选图','听句找词') and q.get('pictures'):
                names=list(q['pictures'])
                correct=q['answer']
                if correct in names and len(names)>=3:
                    others=[n for n in names if n!=correct]
                    new={**q,'options':[correct,*others[1:]],'prompt':'听清楚，找出声音对应的图片。'}
                    new['options']=sorted(new['options'],key=lambda x:identity(x,v.id))
            elif v.lane=='看图认词':
                extra=next((w.label for w in self.topics['vocab'] if w.lane=='看图说词' and w.lesson==v.lesson and w.label not in q['options']),None)
                distractors=[w for w in q['options'] if w!=label]
                new={**q,'options':sorted([label,*distractors[1:]]+([extra] if extra else []),key=lambda x:identity(x,v.id)),
                     'prompt':'看图选单词，注意区别容易读混的词。'}
            elif v.lane=='听音辨词':
                words=[w.label for w in self.topics['vocab'] if w.lane=='听音辨词' and w.lesson==v.lesson]
                extra=next((w for w in words if w not in q['options']),None)
                choices=[label]+[w for w in q['options'] if w!=label][1:]+([extra] if extra else [])
                new={**q,'options':sorted(choices,key=lambda x:identity(x,v.id)),'prompt':'仔细听，这次该选哪个单词？'}
            elif v.lane=='整体认读音节':
                new={**q,'options':sorted([label,'ku','dai','lü'],key=lambda x:identity(x,v.id)),
                     'prompt':'找出可以整体认读的音节。'}
            elif v.lane=='声母和韵母':
                part=label.split(' · ')[1]
                others=['z','c','p','n'] if part=='声母' else ['en','ei','ui','an']
                new={**q,'prompt':f'拼一拼，{label.split(" · ")[0]} 的{part}是哪个？',
                     'options':sorted({q['answer'],*others},key=lambda x:identity(v.id,x))}
            elif v.lane=='同音字':
                new={**q,'prompt':'读一读，补出合适的字。',
                     'body':{'晴':'天气□朗','情':'友□','园':'校□','工':'□厂','公':'□平','圆':'月亮很□','坐':'□在草地上','座':'一□桥','做':'□饭','作':'写□','带':'□来礼物','戴':'□上手套','在':'书□桌上','再':'□来一次','进':'请□门','近':'附□'}[label]}
                new['why']=new['body'].replace('□',label)+'，这里用“'+label+'”。'
            elif v.lane=='量词':
                a,b=label.split(' · ')
                new={**q,'prompt':f'看一看，有两（　）{b}。补上合适的量词。',
                     'options':sorted({a,*[x for x in '辆朵座匹' if x!=a][:2]},key=lambda x:identity(x,v.id))}
            elif v.lane=='近反义词':
                term,relation=label.split(' · ')
                new={**q,'prompt':f'“{q["answer"]}”的{relation}是哪个？','answer':term,
                     'options':sorted([term,'整齐' if relation=='反义词' else next(x for x in q['options'] if x!=q['answer'])],key=lambda x:identity(x,v.id))}
            elif v.lane=='提取信息':
                new={**q,'prompt':'再读一读这段话。'+q['prompt'],
                     'options':sorted([q['answer'],'短文没有提供任何相关线索',next(x for x in q['options'] if x!=q['answer'])],key=lambda x:identity(x,v.id))}
            if not new:continue
            new.update(id='sp'+identity(v.id,'new-prompt'),skill=v.lane)
            new.pop('readQuestion',None)
            alt=self.add(new,v.topic,v.lane,label,form=v.form,deep=v.deep)
            if alt.target!=v.target:
                self.targets[alt.target].remove(alt)
                alt.target=v.target
                self.targets[v.target].append(alt)

    def teacher(self,book,words):
        ref=next(k for k in self.s.lessons if k.startswith(book))
        out=[]
        for index,term in enumerate(words):
            src=self.sounds.get(term)
            out.append(self.make(ref,'write','老师听写单',term,
                '听老师听写单中的词语，在纸上写。' if src else f'请家长报读听写单里的第 {index+1} 个词。',
                term,form='dictate',checkText=term,listen=bool(src),audio=[dict(src=src,lang='zh')] if src else [],
                face=book+term,dynamic=True))
        return out

WHOLE='zhi chi shi ri zi ci si yi wu yu ye yue yuan yin yun ying'.split()
VALID=set('an ang ban bang pan pang man mang fan fang dan dang tan tang nan nang lan lang gan gang kan kang han hang zhan zhang chan chang shan shang ran rang zan zang can cang san sang yan yang jian jiang qian qiang xian xiang lian liang nian niang wan wang guan guang kuan kuang huan huang zhuan zhuang chuan chuang shuan shuang en eng ben beng pen peng men meng fen feng nen neng gen geng ken keng hen heng zhen zheng chen cheng shen sheng ren reng zen zeng cen ceng sen seng in ing bin bing pin ping min ming nin ning lin ling jin jing qin qing xin xing yin ying'.split())

