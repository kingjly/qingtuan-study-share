"""Independent lesson comparison, activity integrity, offline asset and scoring checks.
    python scripts/audit.py --play --audio --write
    python scripts/audit.py --upper --play --audio
"""
from __future__ import annotations
import csv,json,sys,re,argparse,hashlib,tempfile
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'.work/tools')]
from school.learning import Learning,pack_identity
from school.storage import Storage
from curriculum.readout import instruction

BASELINE=ROOT/'curriculum/baseline'
STAGES=("preview","review","practice","extend")
BOOKS=("ca","ma","ea","cb","mb","eb")
def read(path):
    return json.loads(path.read_text('utf8'))
def expected(book):
    with (BASELINE/(book+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def compare(pack,book):
    table=expected(book)
    seen=[v for v in pack["lessons"].values() if v['book']==book]
    fields=('code','unit','title')
    differences=[]
    for i in range(max(len(seen),len(table))):
        base=table[i] if i<len(table) else {}
        actual=seen[i] if i<len(seen) else {}
        if any(actual.get(k)!=base.get(k) for k in fields):
            differences.append(dict(book=book,row=i+1,expected=[base.get(k) for k in fields],actual=[actual.get(k) for k in fields]))
    return differences
def fingerprint(q):
    fields={k:q.get(k) for k in ('prompt','body','art','audio','fields')}
    fields['choices']=sorted(q.get('options',[]))
    return json.dumps(fields,ensure_ascii=False,sort_keys=True)

def inspect(pack,books,manifest):
    refs=set()
    if '4cb286e0b3f400ba.mp3' in manifest:
        # 1.0 handwriting audio retained for existing records.
        refs.add('4cb286e0b3f400ba.mp3')
    characters=set()
    counts=Counter()
    found=set()
    bits=defaultdict(set)
    details=[]
    labels={}
    pictures=set()
    pictures_text='\n'.join((ROOT/'client/src'/x).read_text(encoding='utf8') for x in ['Art.tsx','PictureBook.tsx'])
    diagrams_text='\n'.join((ROOT/'client/src'/x).read_text(encoding='utf8') for x in ['Art.tsx','MathArt.tsx','Diagrams.tsx'])
    baseline={x['code']:x for book in books for x in expected(book)}
    assert not {v['book'] for v in pack['lessons'].values()}-set(books)
    for book,groups in pack.get('characters',{}).items():
        for group in groups:
            for word,src in (group['sounds']|group['examples']).items():
                file=src.split('/')[-1]
                assert manifest[file]=={'lang':'zh','text':word}
                refs.add(file)
    for key,l in pack['lessons'].items():
        code=l['code']
        assert code[:2]==l['book'] and code[0]==l['subject'] and key==l['id'] and key.startswith(code+'-'),code
        assert l['topic'].strip() and l['goal'].strip() and l['edition']==pack['books'][l['book']]['version'],code
        assert set(l['stages'])==set(STAGES) and all(l['stages'].values()),code
        ids=[q for group in l['stages'].values() for q in group]+l['variants']
        assert len(set(ids))==len(ids) and not found.intersection(ids),(code,'重复活动')
        found.update(ids)
        questions=[pack['items'][q] for q in ids]
        assert sum('answer' in q for q in questions)>=10,code
        assert sum('answer' in pack['items'][k] for k in l['stages']['review'])>=5,code
        unique=set()
        for q,ident in zip(questions,ids):
            info=code+' '+q['prompt']+' '+ident
            assert q['id']==ident and q['lesson']==key and q['point'].startswith(key+'-'),info
            assert q['kind'] in ('choice','order','number','speak','open','parts'),info
            assert all(q[k].strip() for k in ('skill','prompt','why')),info
            labels[q['point']]=info
            assert '\\n' not in q.get('body','') and '待补' not in info,info
            kind=q['kind']
            if kind=='speak':
                assert q['audio'],info
            if kind=='open':
                assert q['body'].strip(),info
            if kind in ('speak','open'):
                assert 'answer' not in q,info
            else:
                assert len(q['hints'])==2 and all(h.strip() for h in q['hints']) and q['answer'].strip(),info
                sig=fingerprint(q)
                assert sig not in unique,(info,'重复题面')
                unique.add(sig)
                bits[q['point']].add(sig)
            if kind in ('choice','order'):
                opts=q['options']
                assert len(set(opts))==len(opts)>=3 and all(o.strip() for o in opts),info
                if kind=='choice':
                    assert q['answer'] in opts,info
                    counts['位置'+str(opts.index(q['answer'])+1)]+=1
                    if q.get('pictures'):assert set(opts)<=q['pictures'].keys(),info
                else:
                    correct=q['answer'].split(' → ')
                    assert sorted(correct)==sorted(opts) and correct!=opts,info
            if kind=='parts':
                answers=q['answer'].split(' ｜ ')
                assert len(q['fields'])==len(answers)>=2,info
                for f,ans in zip(q['fields'],answers):
                    assert f['label'] and (ans in f['options'] if f['options'] else ans.isascii() and ans.isdigit()),info
            if q.get('samples'):
                for phrase,url in q['samples'].items():
                    name=url.split('/')[-1]
                    assert manifest[name]==dict(lang='en',text=phrase),info
                    refs.add(name)
            if kind=='number':
                assert q['answer'].isascii() and q['answer'].isdigit() and str(int(q['answer']))==q['answer'] and len(q['answer'])<=5,info
            if q.get("listen"):assert len(q["audio"])==1,info
            if q.get("dictation"):assert q['kind']=='open' and len(q['audio'])>=3,info
            if q.get('readQuestion'):
                r=q['readQuestion'].rsplit('/',1)[1]
                assert not q['audio'] and q['readQuestion']=='/media/'+r
                assert manifest[r]==dict(lang='zh',text=instruction(q)),info
                refs.add(r)
            else:assert q['audio'],info
            if q.get('hintSound'):
                refs.add(q['hintSound'].split('/')[-1])
                assert q['hintSound'].startswith('/media/') and manifest[q['hintSound'].split('/')[-1]]['lang']=='zh',info
            for line in q['audio']:
                name=line['src'].split('/')[-1]
                assert line['src']=='/media/'+name and re.fullmatch('[a-f0-9]{16}.mp3',name),info
                assert manifest[name]['lang']==line['lang'] and line['text'].strip(),info
                assert (manifest[name]['text']==line['text'] or line['text'].replace('PE','P E')==manifest[name]['text']),info
                refs.add(name)
            if q.get('voices'):
                assert set(q['voices'])==set(q['options']) and not q.get('listen'),info
                for term,src in q['voices'].items():
                    name=src.split('/')[-1]
                    assert src=='/media/'+name and manifest[name]=={'lang':'en','text':term},info
                    refs.add(name)
            pictures.update(q.get('pictures',{}).values())
            for k in ('art','hintArt','resultArt'):
                if k not in q:continue
                a=q[k]
                t=a['type']
                assert "type==='"+t+"'" in diagrams_text,(info,t)
                if t in ('writing','startHanzi'):characters.update(a['values'])
                if t=='picture':pictures.add(a['values'][0])
                if t=='pack':
                    n,d,z=a['values']
                    assert n>0 and d>=2 and 0<=z<=n//d,(info,t)
                    if k=='resultArt':assert q['answer']==f'{n//d} 盒，剩 {n%d} 个',info
            counts[kind]+=1
        details.append([code,pack['books'][l['book']]['name'],l['unit'],l['title'],baseline[code]['section'],l['topic'],
                        *[len(l['stages'][s]) for s in STAGES],len(l['variants']),sum('answer' in q for q in questions),
                        len({a['src'] for q in questions for a in q['audio']}|{url for q in questions for url in q.get('samples',{}).values()}|{src for q in questions for src in q.get('voices',{}).values()}|{q[k] for q in questions for k in ('readQuestion','hintSound') if q.get(k)}),pack['books'][l['book']]['verify'],sum(bool(q.get('challenge')) for q in questions)])
    assert all(counts['位置'+str(v)] for v in range(1,4))
    assert found==set(pack['items']),'发现没有入口的活动'
    assert refs==set(manifest) and refs=={p.name for p in (ROOT/'media').glob('*.mp3')},'音频与文稿未逐一对应'
    for k,v in bits.items():assert len(v)>1,('缺少不同题面的变式',labels[k])
    for picture in pictures:
        assert re.search(r'\b'+re.escape(picture)+r'\s*:',pictures_text) or "'"+picture+"'" in pictures_text,picture
    for name in refs:
        assert (ROOT/'media'/name).stat().st_size>1800,name
        v=manifest[name]
        assert name.startswith(hashlib.sha256(json.dumps([v['lang'],v['text']],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:16])
    for ch in characters:
        data=read(ROOT/'client/public/strokes'/(str(ord(ch))+'.json'))
        assert len(data['strokes'])==len(data['medians'])>0,ch
    print(dict(counts))
    print(len(details),'课程',len(found),'活动',len(bits),'可换题知识点',len(characters),'字',len(pictures),'插图',len(refs),'段示范',flush=True)
    return details,counts
def audio(manifest):
    import miniaudio
    import numpy as np
    times=defaultdict(list)
    transcriptions=read(ROOT/'content/mandarin.json')
    assert set(transcriptions)=={v['text'] for v in manifest.values() if v['lang']=='zh'}
    for name,entry in manifest.items():
        samples=miniaudio.decode((ROOT/'media'/name).read_bytes(),nchannels=1,sample_rate=16000).samples
        pcm=np.asarray(samples,dtype=np.int16)
        n=len(pcm)
        assert 0.39*16000<=n<60*16000 and pcm.max()>800 and pcm.min()<-800,name
        assert np.count_nonzero(np.abs(pcm)>300)>900,(name,entry)
        if entry['lang']=='zh':
            t=entry['text']
            syllables=len(re.findall('[一-鿿]',t))
            assert syllables==len(transcriptions[t].replace('/','').split()),(name,t)
            assert .115*syllables<n/16000<.65*syllables+1.85,(t,n/16000)
            # A trace of silence and MP3 padding are normal. A long empty
            # clause or a single unvoiced pulse is not a valid reading.
            assert np.count_nonzero(np.abs(pcm)>120)>=syllables*320,(name,t)
        times[entry['lang']].append(n/16000)
    for k,v in times.items():
        print(k,len(v),'duration(s)',round(sum(v),1),'range',round(min(v),2),round(max(v),2))

def simulate(pack):
    """Actually use the production SQLite scoring paths, including alternative-only items."""
    with tempfile.TemporaryDirectory(prefix="青团内容校验") as tmp:
        study=Learning(Storage(Path(tmp),pack))
        n=0
        with study.store.connect(write=True) as c:
            for key,lesson in study.lessons.items():
                extra=lesson['variants']
                for stage in (*STAGES,'variants'):
                    if stage=='variants':
                        if not extra:continue
                        p=study.plan(study.today(),key,"practice",extra,source="parent")
                        study.save_task(c,p)
                        result=study.study(c,task=p['id'])
                    else:result=study.study(c,lesson=key,stage=stage)
                    for q in result['questions']:
                        expected=study.items[q['id']]
                        assert not q.get('result') and not q['revision'] and not q.get('answer'),q['prompt']
                        data=dict(id='test-'+q['work'],work=q['work'],revision=q['revision'])
                        if 'answer' in expected:
                            if q.get('listen'):
                                assert not q['audio'][0].get('text') and ' · ' not in q['skill']
                            ans=study.event(c,how='try',answer=expected['answer'],**data)
                            assert ans['question']['result']=='independent',q['prompt']
                            assert study.alternative(c,dict(id=q['work'],item=q['id'],point=q['point']),study.today())!=q['id']
                        else:
                            ans=study.event(c,how='finish',**data)
                            assert ans['question']['result']==q['kind']
                        assert ans['question']['why']==expected['why']
                        n+=1
            assert c.execute("SELECT COUNT(*) FROM work WHERE finished IS NOT NULL").fetchone()[0]==n==len(study.items)
            print(n,'次完成，全部可判定或自查。')
def write(pack,books,detail,counts):
    with (ROOT/'docs/逐课覆盖.csv').open('w',newline='',encoding='utf-8-sig') as f:
        csv.writer(f).writerows([['课号','分册','单元','教学条目','栏目','学习目标','预习','复习','练习','拓展','补充变式','客观题总数','音频段数','版本核对状态','其中挑战题'],*detail])
    lines=['# 青团学堂课程核对清单','',f"内容版本 {pack_identity(pack)}。详细条目可查 [逐课覆盖表](逐课覆盖.csv)，表中数字按独立活动计数。每行按目录确认课号、单元和条目名，再检查四个学习入口、题目、变式和资源。",'',
            '| 教材 | 单元及专项分组 | 应有 | 四项齐全 | 缺失 | 重复 | 客观题含变式 | 其中挑战题 | 朗读及动手 | 实书核对 |',
            '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |']
    for book in books:
        rows=[v for v in detail if v[0].startswith(book)]
        num=sum(v[11] for v in rows)
        nt=sum(sum(v[6:11]) for v in rows)
        hard=sum(v[14] for v in rows)
        status='上册按公开目录' if book[1]=='a' else '2027 春全部待核'
        lines.append(f"| {rows[0][1]} | {len(set(v[2] for v in rows))} | {len(expected(book))} | {len(rows)} | 0 | 0 | {num} | {hard} | {nt-num} | {status} |")
    lines.extend(['',f"共 {len(detail)} 个教学条目，{counts['choice']} 个选择题、{counts['number']} 个填数题、{counts['parts']} 个多问组合题、{counts['order']} 个排序题、{counts['speak']} 个朗读或跟读活动和 {counts['open']} 个开放活动。变式用于错题回访和家长加练。分册中的开放任务包括需要结合课本、纸笔和实物进行的活动。",
       '', '## 字词与纸笔练习','',
       '期末复习可以选取上述全部可判分题，挑战题已含在各册总数中。每课的“课后复习”是基础活动，按单元、整册或已学范围加练，请进入“期末复习”。','',
       '| 语文 | 识字表新字 | 另学读音 | 写字表 | 词语表 | 单元练习单 |','| --- | ---: | ---: | ---: | ---: | ---: |']
    )
    for b,groups in pack['characters'].items():
        cols=[str(sum(len(g[k]) for g in groups)) for k in ('read','poly','write','words')]
        lines.append('| '+pack['books'][b]['name']+' | '+' | '.join(cols)+' | '+str(sum(u.startswith(b) for u in pack['papers']))+' |')
    lines.extend(['','认读、书写和听写单独自查。词语只统计课本附表词条，书写例词用于出题。老师指定词单由家长维护。纸笔练习不计入上表的客观题或活动总数。',
       '', '## 专项与教材边界','',
       '语文合编课按分篇练习，数学专项按教学活动计算，英语韵律练读用原创句子对应课本栏目。目录核对涵盖下表各类活动。题目是按学习目标编写的家庭练习，不含教材全文、官方录音和全部原书习题。图解词典和词表配本册重点词卡，查完整词表时请配合纸质书。',''])
    for book in books:
        kinds=Counter(v[4] for v in detail if v[0].startswith(book))
        lines.append('- '+pack['books'][book]['name']+'包含'+'、'.join(k+' '+str(v)+' 项' for k,v in kinds.items())+'。')
    lines+=['','译林英语 2A 第四单元为 Autumn。下册都需在发书后对印次与顺序，尤其英语二下暂用以 Where’s Kitty? 开篇的 8 单元目录。请在家长端逐册标记核对状态。详见 [教材依据](plan/教材依据.md)。',
            '', '覆盖统计是结构检查。对每条题面、变式、参考解法的教学质量仍建议结合课堂反馈复核。自动测试与浏览器实测范围另见验收结果。']
    (ROOT/'docs/课程覆盖.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
def main():
    parser=argparse.ArgumentParser()
    for arg in ('play','upper','audio','write'):parser.add_argument('--'+arg,action='store_true')
    args=parser.parse_args()
    books=BOOKS[:3] if args.upper else BOOKS
    pack=read(ROOT/'content/courses.json')
    manifest=read(ROOT/'content/narration.json')
    for book in books:
        mismatches=compare(pack,book)
        if mismatches:raise ValueError(mismatches[:5])
    detail,counts=inspect(pack,books,manifest)
    if args.audio:audio(manifest)
    if args.play:simulate(pack)
    if args.write:write(pack,books,detail,counts)
if __name__=='__main__':main()

