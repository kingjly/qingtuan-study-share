"""Build a local clause lexicon so the exercise's pronunciation and spoken text stay together."""
import re,json,os
from pathlib import Path
from pypinyin import lazy_pinyin,Style
from pypinyin.contrib.tone_convert import to_tone3
from pypinyin import load_phrases_dict
def create_lexicon(root,script,model,output):
    known={
       "船长":"chuán zhǎng","绳长出":"shéng cháng chū","那只":"nà zhī","够不着":"gòu bu zháo",
       "晃":"huàng","根地吐":"gēn de tǔ","声地唱":"shēng de chàng","谁的":"shuí de","敕勒歌":"chì lè gē","场景":"chǎng jǐng","寒号鸟":"hán háo niǎo","林子方":"lín zǐ fāng",
       "落下来":"luò xià lai","飞快地":"fēi kuài de","照片":"zhào piàn","漂亮":"piào liang","结实":"jiē shi",
       "上面":"shàng mian","旁边":"páng biān","身子":"shēn zi","爷爷":"yé ye","胖胖":"pàng pàng",
       "外婆":"wài pó","山雀":"shān què","山脚":"shān jiǎo","长着":"zhǎng zhe","长长":"cháng cháng",
       "一只":"yì zhī","两只":"liǎng zhī","干了":"gān le","有的":"yǒu de","红得":"hóng de","漂去":"piāo qù",
       "认真地":"rèn zhēn de","地方":"dì fang","起了":"qǐ le","弯下":"wān xià","山间":"shān jiān",
       "撒下":"sǎ xià","树上":"shù shang","石缝":"shí fèng","传到":"chuán dào","觉得":"jué de",
       "挑起":"tiāo qǐ","还很":"hái hěn","小獾":"xiǎo huān","身子":"shēn zi","柿子":"shì zi","小猫":"xiǎo māo",
       "豆子":"dòu zi","身上":"shēn shang","故事":"gù shi","星星":"xīng xing","泥塘":"ní táng",
       "秋天":"qiū tiān","尾巴":"wěi ba","窗户":"chuāng hu","木头":"mù tou","带子":"dài zi",
       "绿得":"lǜ de","竖得":"shù de","急得":"jí de","跑得":"pǎo de","演得":"yǎn de",
       "角色":"jué sè","扎头发":"zā tóu fà","一行行":"yì háng háng","背起":"bēi qǐ","背着":"bēi zhe",
       "笔直地":"bǐ zhí de","慢慢地":"màn màn de","铺满":"pū mǎn","一两":"yī liǎng",
       "好朋友":"hǎo péng you","行人":"xíng rén","孩子":"hái zi","种下":"zhòng xià",
    }
    for f in (root/'curriculum/texts').glob('c?.txt'):
        for block in f.read_text(encoding="utf8").strip().split('\n\n'):
            for line in block.splitlines()[1:4]:
                word,*py,_=line.split('|')[0].split()
                known[word]=' '.join(py)
    from curriculum.poems import overrides
    known.update(overrides())
    tokens={s.split()[0] for s in (model/'tokens.txt').read_text(encoding="utf8").splitlines() if s.strip()}
    from curriculum.literacy import TABLES
    word_readings={w:py.split() for entries in TABLES.values() for r in entries for w,py in r['words'].items() if len(w)==len(py.split())}
    word_readings.update({'用尽':['yòng','jìn'],'待着':['dāi','zhe'],'结果子':['jiē','guǒ','zi'],'啊':['à']})
    pieces=sorted(known,key=len,reverse=True)
    mapping={}
    # Use the original syllable's citation tone where this acoustic model has no
    # usable short form. The neutral vowels common in the corpus remain unmarked.
    default={s.split()[0]:s.split()[1] for s in (model/'lexicon.txt').read_text(encoding='utf8').splitlines() if len(s.split())==2}
    short={'de','le','zi','zhe','men','er','ma','ba','me','tou','ne'}
    report={}
    for v in script.values():
        if v["lang"]!='zh':continue
        text=v['text']
        parts=re.findall('[\u4e00-\u9fff]+',text)
        for chunk in parts:
            if chunk in mapping:continue
            py=lazy_pinyin(chunk,style=Style.TONE3,neutral_tone_with_five=False)
            covered=set()
            for word in pieces:
                if word not in chunk:continue
                for m in re.finditer(word,chunk):
                    group=set(range(*m.span()))
                    if group&covered:continue
                    covered.update(group)
                    py[m.start():m.end()]=[to_tone3(s).replace('ü','v') for s in known[word].split()]
            for i,ch in enumerate(chunk):
                here=chunk[i:]
                left=chunk[:i]
                if ch=='数':
                    # 数量 and 数一数 use different readings. Do not segment 整千数说出 as 数说.
                    count=(left.endswith(('个地','再','只','只手','往下','往后','按行','段来','还要','一数一'))
                           or here.startswith(('数一数','数星星','数一共','数几下','数到五','数到十','数到整'))
                           or left.endswith('数一'))
                    py[i]='shu3' if count else 'shu4'
                if ch=='长' and i not in covered:
                    py[i]='zhang3' if left.endswith(('成','助','草')) or here.startswith(('长不好','长满','长着','长高','长大','长得','长出','长辈')) else 'chang2'
                if ch=='行' and left.endswith(('一','几','整','十','每','按','两','四')):py[i]='hang2'
                if ch=='量':
                    py[i]='liang4' if left.endswith(('数','力','一个')) or here.startswith('量词') else 'liang2'
                if ch=='只' and left.endswith(tuple('一二三四五六七八九十几少两像每')):py[i]='zhi1'
                if ch=='教' and here.startswith(('教家人','教给')):py[i]='jiao1'
                if ch=='得' and not here.startswith(('得到','得数')):py[i]='de'
                if ch=='地' and (here.startswith(('地估计','地数','地观察','地喊','地提醒','地请','地走','地摆')) or left.endswith(('慢慢','认真','飞快','笔直'))):py[i]='de'
                if ch=='间' and left.endswith('中'):py[i]='jian1'
                if ch=='着' and left.endswith('试'):py[i]='zhe'
                if ch=='为' and here.startswith('为什么'):py[i]='wei4'
                if ch=='给':py[i]='gei3'
                if ch=='差' and left.endswith('相'):py[i]='cha1'
                if ch=='分' and left.endswith('一组'):py[i]='fen1'
                if ch=='薄' and '刀锋' in chunk:py[i]='bao2'
                if i+1<len(chunk) and ch=='一' and i not in covered:
                    if left.endswith(('第','加','减','乘','除以','点','零','个','得')) or here.startswith('一课') and '第' in left or here.startswith(('一加','一减','一乘','一除以','一等于','一是','一合起来')):py[i]='yi1'
                    elif i>0 and chunk[i-1]==chunk[i+1]:py[i]='yi'
                    else:py[i]='yi2' if py[i+1].endswith('4') else 'yi4'
                if ch=='不' and i+1<len(chunk) and py[i+1].endswith('4'):py[i]='bu2'
                if py[i].isalpha() and py[i] not in short:py[i]=default.get(ch,py[i])
                if ch=='量' and '商量' in chunk:py[i]='liang2'
                if ch=='担' and '扁担' in chunk:py[i]='dan4'
                if ch=='亮' and '漂亮' in chunk:py[i]='liang4'
                if chunk in word_readings:
                    target=to_tone3(word_readings[chunk][i]).replace('ü','v')
                    if target in tokens:py[i]=target
                if py[i] not in tokens and py[i].replace('v','u') in tokens:py[i]=py[i].replace('v','u')
            assert len(py)==len(chunk) and set(py)<=tokens,(chunk,py,set(py)-tokens)
            mapping[chunk]=' '.join(py)
        report[text]=' / '.join(mapping[p] for p in parts)
    output.parent.mkdir(exist_ok=True,parents=True)
    # Matcha uses a bounded forward match in the lexicon. Give every known
    # syllable a one-character key, retaining the original punctuation. This
    # leaves the pronunciation of long clauses independent of the segmentation.
    vocabulary=sorted({token for seq in mapping.values() for token in seq.split()})
    codes={token:chr(0x5800+i) for i,token in enumerate(vocabulary)}
    inverse={v:k for k,v in codes.items()}
    assert len(codes)==len(inverse) and set(codes)<=tokens
    encoded={}
    for text,tone_line in report.items():
        stripped=re.sub('[“”《》]','',text)
        syllables=iter(tone_line.replace('/','').split())
        rendered=re.sub('[一-鿿]',lambda _:codes[next(syllables)],stripped)
        assert next(syllables,None) is None
        assert [inverse[ch] for ch in rendered if ch in inverse]==tone_line.replace('/','').split()
        assert all(ch in inverse or ch in '，。？！、' for ch in rendered)
        encoded[text]=rendered
    output.write_text('\n'.join(k+' '+v for k,v in inverse.items())+'\n',encoding='utf-8')
    temp=root/f'content/.syllables-{os.getpid()}.tmp'
    temp.write_text(json.dumps(report,indent=1,ensure_ascii=False,sort_keys=True),encoding='utf8')
    temp.replace(root/'content/mandarin.json')
    return output,encoded

