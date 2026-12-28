"""译林 2A/2B. The audio scripts, example situations and two-beat chants are original practice."""
from pathlib import Path
import re
from .core import readalong,quiz,clip,action,art

from .scaffolds import HINTS

def dialog(title,data,example):
    prompt,a,b,c,hint,why=data.split('|')
    return quiz(title+" · 情境交流",prompt,a,[b,c],hint,example,why)
def rhythm(lib,code,h,rows):
    song,topic,a,ac,b,bc,instruction=h.split('|')
    examples=[clip(a,ac),clip(b,bc)]
    def line(i,reverse=False):
        english,cn=((a,ac),(b,bc))[i]
        wrong=((a,ac),(b,bc))[1-i]
        sample=rows[2+i]
        if reverse:
            return quiz("短句听辨",f"哪一句表示“{cn}”？",english,[wrong[0],sample[3]],
                    "先找句子里最重要的词。",f"试着拍两下手，读一遍 {english}",f"{english} 表示“{cn}”。")
        return quiz("短句听辨","听一听，这句话在说什么？",cn,[wrong[1],sample[4]],
               "先听有没有认识的词，再听完整的一句。",f"试着跟读。{english}",f"{english} 的意思是“{cn}”。",listen=True,audio=[clip(english)])
    def sound(i):
        word,cn,_,phrase,zh=rows[i]
        return quiz("按音找词","哪张单词卡和声音一样？",word,[rows[(i+1)%4][0],rows[(i+2)%4][0]],
               "先听开头的音。",f"这个词开头的字母是 {word[0]}，意思是“{cn}”。",f"{word} 表示“{cn}”。{phrase}",listen=True,audio=[clip(word)])
    def translate(i):
        word,cn=rows[i][:2]
        return quiz("按音找词",f"找出表示“{cn}”的单词。",word,[rows[(i+1)%4][0],rows[(i+3)%4][0]],
               "回忆上一遍听到的声音。",f"开头的字母是 {word[0]}。想想在 {rows[i][3]} 里面听到了哪个词。",
               f"“{cn}”是 {word}。再读一遍帮助记忆。")
    lib.add(code,'韵律练读 · '+song,topic,"跟着节拍读清关键词，再对照课本里的 "+song+" 练一练。",
        preview=[readalong("听节奏","先听两句，再轻声跟读。",examples,instruction)],
        review=[line(0),sound(0),line(1),sound(1),translate(2),
                readalong("节奏跟读","边拍手边读练习句。",examples,"声音清楚，两句之间停一下。",body=instruction)],
        practice=[line(0,True),sound(2),line(1,True),sound(3),translate(0)],
        extend=[action("节奏表演","给课本里的歌谣配动作","翻到 "+song+"，指着书读一读。"+instruction+"再想一个自己的动作。",
                 "请家人听一遍，看能不能从动作猜到一个英语词。再换一行试一试。",audio=examples)])

EXTRA={row.split('|')[0]:[part.split(':',1) for part in row.split('|')[1:]]
       for row in (Path(__file__).parent/'texts'/'word_cards.psv').read_text(encoding='utf8').strip().splitlines()}
def lesson(lib,block,deck):
    lines=block.strip().splitlines()
    head,title,goal=lines[0].split('|')
    prefix,name=head.split(' ',1)
    code=prefix+'01'
    words=[l.split('|') for l in lines[1:-4]]
    assert all(len(w)==5 for w in words) and len(words)>=4,code
    project=name.startswith('Project')
    reference=name.startswith(('Picture','Word'))
    if name.startswith('Unit'):
        for w,c,p,s,z in words:deck[w]=(c,p)
    dialog1,dialog2=[dialog(title,v,example) for v,example in zip(lines[-4:-2],HINTS[prefix],strict=True)]
    projectname,how,check=lines[-2].split('|')
    pictures={c:p for w,c,p,s,z in words if p!='-'}
    clips=[clip(w,c) for w,c,p,s,z in words]
    examples=[clip(s,z) for w,c,p,s,z in words]
    def listen(i,long=False):
        word,cn,p,line,z=words[i]
        def present(candidate):
            return re.search(r'(?<![a-z])'+re.escape(candidate)+r'(?:s|es)?(?![a-z])',line,re.I)
        if long:
            assert present(word), (code,word,line)
            choices=[words[(i+j)%len(words)] for j in range(2,len(words)+1)]
            variants=[cn2 for w2,cn2,*_ in choices if w2!=word and not present(w2)][:2]
            if len(variants)<2:variants.append(words[(i+1)%len(words)][1])
            assert len(variants)==2 and all(not present(v[0]) for v in words if v[1] in variants), (line,variants)
        else:
            variants=[words[(i+k)%len(words)][1] for k in (1,2)]
        ask="听一句话，找出里面的词。" if long else "听一听，选出你听到的那张图。"
        if not pictures and not long:ask="听一听，选出正确的意思。"
        return quiz("听辨 · "+word,ask,cn,variants,
             "再听一次，注意熟悉的声音。",f"边听边读 {word}，看看哪一项和它相配。",f"{word} 表示“{cn}”。"+(f"{line} {z}" if long else "再跟读一次吧。"),
             listen=True,audio=[clip(line if long else word)],**({'pictures':pictures} if pictures else {}))
    first=readalong("单词跟读","点一点，跟着读一读。",clips,
        "指一指，再自己读。试试不看中文意思，你能认出几个？",pictures=pictures)
    preview=[first]
    picture_opts={}
    if prefix=="ea04":
        picture_opts=dict(art=art("picture","autumn"))
        preview.append(readalong("季节表达","看一看，说说天气。",[clip("It's autumn.","秋天到了。"),clip("It's cool.","天气凉爽。")],
                       "把 autumn 的第一个音节读得响一些。",**picture_opts))
    if prefix in EXTRA:
        more=EXTRA[prefix]
        for w,c in more:
            if w in deck and deck[w][0]!=c:
                deck[w]=(deck[w][0]+" / "+c,deck[w][1])
            else:deck.setdefault(w,(c,'-'))
        preview.append(readalong("随身词卡","翻一翻词卡，挑三个词跟读。",clips+[clip(w,c) for w,c in more],
           "先听声音，再打开中文意思。合上卡片，试着自己说出其中两个。",pictures=pictures,deck=True))
    if reference:
        by_word=name.startswith("Word")
        sequence=sorted(deck.items(),key=lambda v:v[0].lower()) if by_word else deck.items()
        cards=[clip(w,c) for w,(c,p) in sequence]
        preview.append(readalong("词卡自查","按首字母翻一翻，选几个词跟读。" if by_word else "翻一翻本册的重点图词卡，选几个跟读。",cards,
           "换一张卡再返回，试着不听示范说一遍。",pictures={} if by_word else {c:p for c,p in deck.values() if p!='-'},deck=True))
    review=[listen(i) for i in range(len(words))]+[dialog1,
      readalong("句子跟读","先听一遍，再自己读。",examples[:3],
                "读清每个句子的关键词，遇到句号停一下。",**picture_opts)]
    practice=[listen(i,True) for i in range(len(words))]+[dialog2]
    task=action("项目实践" if project else "生活口语",projectname,how,check,audio=examples[:2])
    if project or reference:
        review.append(task)
        task=action("成果分享","介绍你的作品" if project else "自创单词卡",
                    how+"\n再给家人做一次小展示，让他选一处想了解的地方。",check+"还可以邀请家人一起改进。",audio=examples[2:])
    lib.add(code,name,title,goal,preview=preview,review=review,practice=practice,extend=[task])
    if lines[-1]!='-':rhythm(lib,prefix+'02',lines[-1],words)

def build(lib):
    for path in sorted(Path(__file__).with_name('texts').glob('e?.txt')):
        deck={}
        for block in path.read_text(encoding='utf8').strip().split('\n\n'):
            if block.strip():lesson(lib,block,deck)

