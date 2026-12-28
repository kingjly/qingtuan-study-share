from .core import quiz,readalong,clip,action
from .literacy import handwriting,enrich

def grandmother(lib):
    words=[clip("外婆","wài pó"),clip("山雀","shān què"),clip("山脚","shān jiǎo"),clip("外婆把甜甜的柿子留给了我。"),clip("山雀在树枝上跳来跳去。")]
    a=quiz("字音辨读","“外婆”的“婆”读什么？","pó",["pá","bó"],"试着叫一声“外婆”。","“山坡”的“坡”读 pō，把声调换成第二声。","婆读 pó，第二声。外婆是妈妈的妈妈。")
    b=quiz("字形辨析","小鸟在林间跳。它是一只山（　）。","雀",["省","少"],"要找一个表示小鸟的字。","上面是“小”，下面有表示鸟的“隹”。","山雀的“雀”下边是“隹”。")
    c=quiz("语境选词","外婆的家在山的最下面，也就是（　）。","山脚",["山顶","山腰"],"摸摸自己身体上最低的地方。","把山想成一个人，山顶像头，山腰像腰。","山最下面的部分叫山脚。")
    d=quiz("阅读理解","外婆总给孩子留一份山里的果子，能看出什么？","她很惦记孩子",["她不喜欢果子","她忘了有果子"],"想一想“留一份”是留给谁。","好吃的东西，外婆特意等孩子来吃。","外婆把好吃的留给孩子，说明她心里想着孩子。")
    e=quiz("表达顺序","先说“山里的宝贝多”，接哪句更清楚？","有甜柿子，还有会唱歌的山雀。",["宝贝真多，特别多。","我家住在学校旁边。"],"举一个例子给大家听。","说完“多”，再告诉大家具体有哪些。","先总说再举例，别人更容易想象。")
    vs=[
      quiz("字音辨读","“山雀”的“雀”读什么？","què",["qiè","qué"],"读读“孔雀”。","“雀”和“确实”的“确”同音。","山雀的“雀”读 què，第四声。"),
      quiz("字形辨析","外婆住在山（　）下。","脚",["却","去"],"这个字也表示身体的一部分。","左边常见于腿、脸、脖这些字。","脚有月字旁，山脚是山的底部。"),
      quiz("语境选词","天一亮，我听见树上的（　）在唱歌。","山雀",["柿子","栗子"],"谁能发出歌声？","要选一种生活在树上的小鸟。","山雀会鸣叫，另外两样是果实。"),
      quiz("阅读理解","读到山雀在树林里蹦来跳去，你觉得它怎样？","活泼",["一动不动","困得睡着了"],"想象它的动作。","连着跳了好几下，很有精神。","“蹦来跳去”写出了山雀的活泼。"),
      quiz("表达顺序","想说“果子真多”，哪句适合接下去？","有山楂、柿子，还有栗子。",["这儿没有果树。","我把鞋带系好了。"],"接着说有哪些果子。","句子要围绕“果子多”来写。","举出三种果子，让人一下明白有多丰富。")]
    a['hintSound']=words[0]['src']
    vs[0]['hintSound']=words[1]['src']
    vs[0]['hints'][1]='听一听“山雀”。“雀”的声音是向上扬，还是向下落？'
    for question,word in [(b,words[1]),(vs[1],words[2])]:
        question.update(hintArt=art('startHanzi',question['answer']),resultArt=art('hanzi',question['answer']),hintSound=word['src'])
    lib.add("ca0302","5 去外婆家","山里的宝贝","学会读“婆、雀”，从动作和小事读懂亲情。",
       preview=[readalong("读词","翻到《去外婆家》，找一找这三个词。",words[:3],"读清“婆”的声母，试着指着课文再读一遍。"),action("课前观察","翻到《去外婆家》","在课文里找一找，山上有吃的、玩的，还有什么？","你可以指着图，讲讲自己最想去看哪一样宝贝。")],
       review=[a,b,c,d,e,readalong("朗读","先听一听，再自己读两句话。",words[3:],"把“甜甜的”和“跳来跳去”读得有感情。")],
       practice=vs+list(handwriting('ca0302')),extend=[action("讲经历","讲一次开心的做客经历","先说去了谁家，再说一件有意思的事。也可以想象自己去了外婆家。","听的人能说出你去了哪里、遇到了什么、为什么开心，就讲清楚了。")])

from pathlib import Path
from .core import art
from .poems import POEMS,poem
from .scaffolds import HINTS

# Keep the sound of a neutral syllable in a word, including the same tone option
# in a different position. All distractors use the same initial and final.
TONES=('aāáǎà','oōóǒò','eēéěè','iīíǐì','uūúǔù','üǖǘǚǜ')
def other_tones(py):
    for group in TONES:
        match=next((c for c in group[1:] if c in py),None)
        if match:
            i=group.index(match)-1
            return [py.replace(match,group[1+(i+1)%4]),py.replace(match,group[1+(i-1)%4])]
    # Avoid testing a neutral tone out of context.
    raise ValueError('请把目标字改为非轻声字 '+py)

def read_word(line):
    raw,sentence=line.split('|')
    word,*py,letters=raw.split()
    assert len(word)==len(py) and word in sentence and len(set(letters))==3,line
    pos=word.index(letters[0])
    target=py[pos]
    sounds=quiz("字音辨读",f"“{word}”的“{letters[0]}”怎么读？",target,other_tones(target),
       f"把“{word}”放进句子中读一遍，听听声调。",f"点一下听词语，再跟着念。留意第 {pos+1} 个音节的声调。",
       f"在“{word}”里，“{letters[0]}”读 {target}。再读一遍，{' '.join(py)}。",body=sentence,hintSound=clip(word)["src"])
    gap=word[:pos]+"（　）"+word[pos+1:]
    chars=quiz("字形辨析",sentence.replace(word,gap),letters[0],list(letters[1:]),
        f"读一读，想想空格要和旁边哪个字组成词。","听一听词语，再看起笔。哪一个字的开头和图里一样？",
        f"这里是“{word}”。{sentence}",hintArt=art('startHanzi',letters[0]),resultArt=art('hanzi',letters[0]),hintSound=clip(word)['src'])
    return word,clip(word,' '.join(py)),clip(sentence),sounds,chars,letters[0]
def reading(topic,line,example):
    q,a,b,c,h,why=line.split("|")
    if q.startswith('@'):
        return dict(kind="order",skill=topic,prompt=q[1:],answer=' → '.join((a,b,c)),options=[a,b,c],hints=[h,example],why=why)
    return quiz(topic,q,a,[b,c],h,example,why)

def entry(lib,block):
    head,*lines=block.splitlines()
    assert len(lines)==6,head
    heading,topic,goal=head.split('|')
    code,name=heading.split(' ',1)
    words,clips,sentences,tones,shapes,chars=zip(*(read_word(l.strip()) for l in lines[:3]))
    comprehension=[reading(topic,l.strip(),example) for l,example in zip(lines[3:5],HINTS[code],strict=True)]
    def fill(i):
        word=words[i]
        sentence=sentences[i]['text']
        after=sentence.replace(word,'（　）')
        return quiz("语境选词","哪个词放进去最合适？",word,[v for v in words if v!=word],
             "先把句子从头读到尾，再把三个词分别放进去。","听听这句话。回想空格前后各在说什么，再把听到的词放进去。",
             f"放入“{word}”就读通了。{sentence}",body=after,hintSound=sentences[i]["src"])
    focus=name.split(" · ")[-1]
    prompt,instruction,criteria=lines[-1].strip().split('|')
    extension=action("表达与实践",prompt,instruction,criteria)
    intro=action("课前观察",f"翻到《{focus}》，先看一看。",goal,
          "把你看到的一个词或一幅图指给家人看。带着一个想知道的问题，再去读一读。")
    read=readalong("朗读","先听一句，再跟一句。",list(sentences),
          "字音读清楚，遇到逗号停一停。挑最喜欢的一句，再读给家人听。")
    if "古诗" in name:
        read["body"]="这是帮助你想象画面的句子。再翻到《"+focus+"》，对照课本把原诗读给家人听。"
    task,check=handwriting(code)
    review=[tones[0],shapes[1],comprehension[0],fill(2),shapes[0],read]
    if code in POEMS:review.append(poem(code,focus))
    practice=[fill(1),tones[2],shapes[2],comprehension[1],fill(0),task,check]
    if "园地" in name or '读书吧' in name or '表' in name:
        review.append(extension)
        extension=action("拓展交流","把你的发现教给家人",instruction+"\n再请家人换一个例子，你来听一听，想想可以补充什么。",criteria+"听完对方的话，再说一处新的发现。")
    lib.add(code,name,topic,goal,
       preview=[intro,readalong("读词","看着词语，听一听，自己读。",list(clips),
                   "读一遍词语，再挑一个词说句话。记不住的字，可以回课本找一找。")],
       review=review,practice=practice,extend=[extension],variants=[tones[1]])
def build(lib):
    enrich(lib)
    grandmother(lib)
    for f in sorted(Path(__file__).with_name('texts').glob('c?.txt')):
        for block in f.read_text(encoding='utf8').strip().split('\n\n'):
            if block.strip():entry(lib,block.strip())

