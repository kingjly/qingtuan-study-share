import {lazy,Suspense,useEffect,useState} from 'react'
import {ArrowRight,BookOpen,Check,RotateCcw,PencilLine} from 'lucide-react'
import {api} from './api'
import {go,message,type Catalog,type Home} from './model'
import {Back,Listen,Alert,Loading,Meter} from './ui'
import './literacy.css'

const Writer=lazy(()=>import('./Writer'))
type Terms=Record<string,string>
type Row={codes:string[];name:string;read:Terms;poly:Terms;write:Terms;words:Terms;cues:Terms;sounds:Terms;examples:Terms}
type Info={papers:Record<string,PaperData>;groups:Row[];sheet:string[];marks:Record<string,number>;epoch:string}
const labels={read:'会认字',poly:'多音字',write:'会写字',words:'词语听写',teacher:'老师听写单'}
type Kind=keyof typeof labels
const kinds=Object.keys(labels) as Kind[]
const guides={
 read:'看字读出声音。带“也要写”的字还在本课写字表里。',
 poly:'看看这个字在词里怎么读。单练这里的新读音。',
 write:'先看拼音和组词，在纸上补出空着的字。写完再看范字和笔顺。',
 words:'课本词语表供选练。听一听，在纸上写好，再打开核对。',
 teacher:'这是家长录入的本册听写范围。没有录音的词，请家长按顺序报读。'
}
type Card={term:string;key:string;py?:string;cue?:string;src?:string;row?:Row;number?:number}

function list(info:Info,rows:Row[],kind:Kind):Card[]{
 if(kind==='teacher'){
  const src=Object.assign({},...info.groups.map(r=>({...r.examples,...r.sounds})))
  return info.sheet.map((term,i)=>({term,number:i+1,key:'teacher/'+term,src:src[term]}))
 }
 return rows.flatMap(row=>Object.keys(row[kind]).map(term=>({
   row,term,key:row.codes[0]+'/'+kind+'/'+term,py:row[kind][term],src:kind==='words'?row.sounds[term]:row.examples[row.cues[term+(kind==='poly'?'*':'')]],
   cue:row.cues[term+(kind==='poly'?'*':'')]
 })))
}
const sortForDrill=(cards:Card[],kind:Kind)=>{
 const copy=cards.slice()
 if(kind!=='teacher')for(let i=copy.length-1;i>0;i--){
  const j=Math.floor(Math.random()*(i+1))
  ;[copy[i],copy[j]]=[copy[j],copy[i]]
 }
 return copy
}
function useList(book:string){
 const [data,set]=useState<Info>()
 const [error,fail]=useState('')
 const [refresh,inc]=useState(0)
 useEffect(()=>{
  let live=true
  fail('');set(undefined)
  api<Info>('literacy/'+book).then(v=>{if(live)set(v)}).catch(e=>{if(live)fail(message(e))})
  return ()=>{live=false}
 },[book,refresh])
 return {data,set,error,fail,reload:()=>inc(n=>n+1)}
}
const stamp=(v:number)=>v===1?'已自查':v===2?'再练':''
import {Ink} from './Ink'
import {identifier as sessionId} from './api'
export function Literacy({home,catalog,route}:{home:Home;catalog:Catalog;route:string[]}){
 const book=route[1]==='cb'?'cb':'ca'
 const {data,set,error,fail,reload}=useList(book)
 const [scope,unit]=useState(new RegExp('^'+book+'0[1-8]$').test(route[2])||route[2]==='class'?route[2]:'book')
 const [lesson,pick]=useState(route[3]||'')
 const [kind,select]=useState<Kind>(route[2]==='teacher'?'teacher':route[3]===book+'0903'?'words':route[3]===book+'0902'?'write':'read')
 const [batch,train]=useState<Card[]>([])
 const [i,move]=useState(0)
 const [open,show]=useState(false)
 const [busy,lock]=useState(false)
 const [weak,only]=useState(false)
 const selfWriting=['words','teacher','write'].includes(kind)
 const protect=!!batch[i]&&selfWriting&&!open
 useEffect(()=>{
  if(!protect)return
  const id=sessionId()
  const change=(active:boolean)=>void api('assist/words',{epoch:home.epoch,id,active}).catch(()=>{})
  change(true)
  const timer=window.setInterval(()=>{if(!document.hidden)change(true)},60000)
  return()=>{window.clearInterval(timer);change(false)}
 },[protect,home.epoch])
 if(!data)return error?<Alert msg={error} retry={reload}/>:<Loading/>
 const info=data
 const current=home.positions.c
 const eligible=current&&!home.conflicts.includes(book)?info.groups.filter(g=>g.codes.some(k=>k<=current)):[]
 const part=scope==='class'?eligible:scope==='book'?info.groups:info.groups.filter(g=>g.codes[0].startsWith(scope))
 const row=part.find(r=>r.codes.includes(lesson))
 const rows=row?[row]:part
 const cards=list(info,rows,kind)
 const hard=cards.filter(a=>info.marks[a.key]===2)
 const subset=weak?hard:cards
 const target=batch[i]
 const back='#review/'+book+'/'+(route[2]==='teacher'?'book':route[2]||'book')
 function top(){window.scrollTo(0,0)}
 function start(a:Card[]){show(false);move(0);train(a);fail('');top()}
 function change(k:Kind){select(k);only(false)}
 async function mark(value:number){
  if(busy||!target)return
  lock(true);fail('')
  try{
   const marks=await api<Info['marks']>('literacy',{book,epoch:info.epoch,key:target.key,value})
   set({...info,marks});show(false);move(i+1);top()
  }catch(e){fail(message(e))}finally{lock(false)}
 }
 const marked=batch.filter(a=>info.marks[a.key]===2)
 if(batch.length)return <div className="narrow word-drill c">
  <div className="between"><button className="line" disabled={busy} onClick={()=>start([])}><BookOpen size={20}/>回字词表</button>
   <b>{labels[kind]} · {Math.min(i+1,batch.length)} / {batch.length}</b></div>
  <Meter done={i} total={batch.length}/>
  <Alert msg={error}/>
  {target?<section className="word-paper" key={target.key}>
   <p className="muted">{target.row?.name||'老师听写单 · 第 '+target.number+' 个'}</p>
   <h1>{kind==='read'||kind==='poly'?'大声读一读':kind==='write'?'空格里写什么字？':'听一听，在纸上写'}</h1>
   {kind==='read'||kind==='poly'?<div className="word-front">{kind==='poly'?target.cue:target.term}</div>:
    kind==='write'?<div className="word-front"><small>{target.py}</small>{target.cue?.replaceAll(target.term,'□')}</div>:
    target.src?<Listen label="听词语" clip={{lang:'zh',src:target.src}}/>:<p className="word-prompt">请家长报读听写单中的第 {target.number} 个词。</p>}
   {kind==='write'&&target.src&&<Listen label="听组词" clip={{lang:'zh',src:target.src}}/>}
   {selfWriting&&<div className="qt-assist"><Ink home={home} protected/></div>}
   {!open?<div className="word-buttons"><button className="primary" onClick={()=>show(true)}>{kind==='read'||kind==='poly'?'读完看拼音':'写好后核对'}<ArrowRight size={20}/></button></div>:
    <div className="word-answer" aria-live="polite">
     <strong>{target.term}{target.py&&<span>{target.py}</span>}</strong>
     {kind==='write'&&<><p>先核对纸上的字，再点开笔顺看看。</p>
      <details><summary>看笔顺，练一练</summary><Suspense fallback={<Loading/>}><Writer chars={[target.term]}/></Suspense></details></>}
     {(kind==='poly'||kind==='read')&&target.src&&<div><Listen label={'听组词 · '+target.cue} clip={{lang:'zh',src:target.src}}/></div>}
     {kind==='read'&&<p>{target.row?.write[target.term]?'这个字本课也要会写。':'这课先读准就好。'}</p>}
     <div className="word-buttons"><button className="line" disabled={busy} onClick={()=>mark(2)}><RotateCcw size={18}/>再练一次</button>
      <button className="primary" disabled={busy} onClick={()=>mark(1)}><Check size={18}/>我会了</button></div>
    </div>}
  </section>:<section className="word-paper"><h1>这一组练完了！</h1><p>自查了 {batch.length} 项，{marked.length?'还有 '+marked.length+' 项想再练。':'休息一下眼睛吧。'}</p>
   <div className="word-buttons">{!!marked.length&&<button className="primary" onClick={()=>start(marked)}>再练这 {marked.length} 项</button>}<button className="line" onClick={()=>start([])}>换一组</button></div></section>}
  <p className="small-center">按实际情况自己核对，结果会给家人看。</p>
 </div>
 const units=[...new Set(info.groups.map(r=>r.codes[0].slice(0,4)))]
 return <div className="literacy c">
  <div className="heading page-title"><h1>我的字词表</h1><Back to={back.slice(1)} label="回到复习"/></div>
  <div className="word-board">
   <div className="word-filters">
    <label>课本<select value={book} onChange={e=>go('words/'+e.target.value+'/'+(kind==='teacher'?'teacher':'book'))}><option value="ca">语文二上</option><option value="cb">语文二下</option></select></label>
    {kind!=='teacher'&&<><label>范围<select value={scope} onChange={e=>{unit(e.target.value);pick('');only(false)}}>
     <option value="book">整册</option>{eligible.length>0&&<option value="class">跟着课堂</option>}
     {units.map(u=><option value={u} key={u}>{catalog.lessons.find(l=>l.code.startsWith(u))?.unit}</option>)}</select></label>
     <label>课次<select value={row?.codes[0]||''} onChange={e=>{pick(e.target.value);only(false)}}><option value="">全部课次</option>{part.map(r=><option key={r.name} value={r.codes[0]}>{r.name}</option>)}</select></label></>}
   </div>
   {route[3]&&!row&&!info.groups.some(r=>r.codes.includes(route[3]))&&<p className="muted">这页没有单列字表，下面可按单元或课次选练。</p>}
   <div className="word-tabs" role="group" aria-label="字词类型">{kinds.map(k=><button key={k} aria-pressed={kind===k} onClick={()=>change(k)}>{labels[k]} <b>{list(info,rows,k).length}</b></button>)}</div>
   <p className="word-guide">{guides[kind]}</p>
   {cards.length>0?<><div className="word-toolbar">
    <button className="primary" disabled={!subset.length} onClick={()=>start(sortForDrill(subset,kind).sort((a,b)=>kind==='teacher'?0:Number(info.marks[a.key]===1)-Number(info.marks[b.key]===1)).slice(0,kind==='teacher'?50:10))}><PencilLine size={19}/>练 {Math.min(subset.length,kind==='teacher'?50:10)} 项</button>
    <label className="check"><input type="checkbox" checked={weak} onChange={e=>only(e.target.checked)}/>只看要再练的（{hard.length}）</label>
    <span>标记会了 {cards.filter(a=>info.marks[a.key]===1).length} / {cards.length}</span>
   </div>
   {weak&&!hard.length&&<p className="word-blank">这里暂时没有标为“再练”的字词。</p>}
   <div className="word-index">
    {subset.map(a=><button className="word-item" key={a.key} data-check={info.marks[a.key]||0} onClick={()=>start([a])}>
      <b>{kind==='poly'?a.cue:a.term}</b><span>{a.py||('第 '+a.number+' 个')}</span>
      {kind==='read'&&a.row?.write[a.term]&&<small>也要写</small>}
      {stamp(info.marks[a.key])&&<small>{stamp(info.marks[a.key])}</small>}
    </button>)}
   </div></>:<p className="word-blank">{kind==='teacher'?'请家长到“家长中心 → 安排任务 → 老师听写单”添加词语。':'这里没有单列这一类字词，试试换个范围。'}</p>}
  </div>
  <p className="small-center">认读、书写和听写分别自查，和答题成绩分开记。以学校用书和老师要求为准。</p>
 </div>
}

export function TeacherSheet(){
 const [book,select]=useState('ca')
 const [expanded,open]=useState(false)
 return <details className="parent-panel teacher" onToggle={e=>open(e.currentTarget.open)}>
  <summary>老师听写单与字词自查</summary>
  <p>每册保存一张当前清单。孩子可在期末复习里点“认字、写字和听写”，再选“老师听写单”。</p>
  <div className="tabs">{['ca','cb'].map((b,i)=><button key={b} aria-pressed={book===b} onClick={()=>select(b)}>语文二{i?'下':'上'}</button>)}</div>
  {expanded&&<EditSheet key={book} book={book}/>}
 </details>
}
function EditSheet({book}:{book:string}){
 const {data,set,error,fail,reload}=useList(book)
 const [draft,edit]=useState<string>()
 const [busy,lock]=useState(false)
 const [notice,save]=useState('')
 if(!data)return error?<Alert msg={error} retry={reload}/>:<Loading/>
 const info=data
 const value=draft??info.sheet.join('、')
 const words=Array.from(new Set(value.split(/[\s，、,。；;]+/).filter(Boolean)))
 const invalid=words.length>50||words.some(w=>!/^[一-鿿]{1,8}$/.test(w))
 async function submit(){
  fail('');save('');lock(true)
  try{
   const saved=await api<Info>('parent/literacy',{book,words,previous:info.sheet,epoch:info.epoch})
   set(saved);edit(undefined);save('已保存 '+saved.sheet.length+' 项，请孩子重新打开字词表。')
  }catch(e){fail(message(e))}finally{lock(false)}
 }
 return <div className="sheet-form">
  <label>按报读顺序填入字词
   <textarea rows={3} value={value} disabled={busy} onChange={e=>{edit(e.target.value);save('')}} placeholder="例如　仔细、椅子、自信"/>
  </label>
  <p className={invalid?'warm':'muted'}>共 {words.length} / 50 项，用空格或逗号分隔。每项 1 至 8 个汉字，重复的只留一个。保存会替换本册清单，移除的词会同时清掉本单的自查标记。</p>
  <div className="buttons"><button className="primary" disabled={busy||invalid||draft===undefined} onClick={submit}>{words.length?'保存听写单':'清空本册听写单'}</button>
   <button className="line" disabled={busy} onClick={()=>{edit(undefined);save('');reload()}}>重新读取</button></div>
  <Alert msg={error}/>{notice&&<p role="status">{notice}</p>}
  {!!info.sheet.length&&<ol className="report-sheet">{list(info,[],'teacher').map(a=><li key={a.key}>{a.term} · {a.src?'有录音':'请家长报读'}</li>)}</ol>}
  <h3>孩子的自查记录</h3>
  <p className="muted">下表按自我核对记录。写字和听写建议用纸笔抽查。</p>
  {kinds.map(k=>{
    const cards=list(info,info.groups,k)
    const marked=cards.filter(a=>info.marks[a.key]===2)
    const total=cards.filter(a=>info.marks[a.key]===1).length
    return <div className="sheet-line" key={k}><b>{labels[k]}</b>　自评会了 {total} / {cards.length}　再练 {marked.length}
      {!!marked.length&&<p>{marked.map(a=>(k==='poly'?a.cue:a.term)).join('、')}</p>}</div>
  })}
 </div>
}

type PaperData={title:string;body:string;blanks:{ch:string;py:string;cue:string}[];ask:string;key:string;questions:{ask:string;key:string}[]}
export function Paper({catalog,route}:{catalog:Catalog;route:string[]}){
 const book=route[1]==='cb'?'cb':'ca'
 const {data,error,reload}=useList(book)
 const [keys,check]=useState(false)
 if(!data)return error?<Alert msg={error} retry={reload}/>:<Loading/>
 const unit=Object.hasOwn(data.papers,route[2])?route[2]:book+'01'
 const paper=data.papers[unit]
 const unitName=(key:string)=>catalog.lessons.find(l=>l.code.startsWith(key))?.unit.split('·')[0]
 const heading=catalog.books[book].name+' · '+unitName(unit)
 return <div className="papers">
  <div className="paper-actions">
   <Back to={'review/'+book+'/'+unit} label="回到复习"/>
   <select aria-label="选择练习单" value={unit} onChange={e=>go('paper/'+book+'/'+e.target.value)}>{Object.keys(data.papers).map(k=><option value={k} key={k}>{unitName(k)}</option>)}</select>
   <button className="line" onClick={()=>check(!keys)} aria-expanded={keys}>{keys?'收起参考答案':'家长核对要点'}</button>
   <button className="primary" onClick={()=>window.print()}>{keys?'打印练习和答案':'打印练习单'}</button>
  </div>
  <p className="paper-note">用纸笔作答，也可以对着屏幕说给家人听。核对时可以有不同的说法，记得告诉家人你从哪里看出来的。</p>
  <section className="paper-page">
    <header><b>{heading}</b><span>姓名 __________　日期 __________</span></header>
    <h1>字词和阅读练习单</h1>
    <h2>一、看拼音，补上方格里的字。</h2>
    <div className="fill-ins">{paper.blanks.map(b=><div key={b.ch}><small>{b.py}</small><b>{b.cue}</b></div>)}</div>
    <h2>二、把意思写清楚。</h2><p>{paper.ask}</p><div className="write-lines"/>
    <h2>三、读短文，想一想，写一写。</h2>
    <article><h3>{paper.title}</h3><p>{paper.body}</p></article>
    {paper.questions.map((a,i)=><div key={i} className="paper-q"><p><b>{i+1}．</b>{a.ask}</p><div className="write-lines"/></div>)}
    <footer><span>青团学堂　·　独立练习</span><span>□ 我检查了错别字和标点</span></footer>
  </section>
  {keys&&<section className="paper-page paper-key">
    <header><b>{heading}</b><span>家庭核对页</span></header>
    <h1>家长核对要点</h1>
    <h2>一、本单元写字表选练</h2>
    <p>{paper.blanks.map(b=>b.cue.replaceAll('□',b.ch)+'（'+b.ch+'）').join('　')}</p>
    <p>只核对补写的字。能读、看着能写和不看能写，请分开确认。隔天遮住范字再试一次。</p>
    <h2>二、句子示例</h2><p>{paper.key}</p>
    <h2>三、《{paper.title}》</h2>
    {paper.questions.map((a,i)=><div key={i} className="paper-q"><b>{i+1}．{a.ask}</b><p>{a.key}</p></div>)}
    <h2>核对时可以这样问</h2>
    <p>先请孩子指给您看，哪几个词支持他的想法。再让他用自己的话说一遍，最后检查写下的句子有没有漏掉理由。能说清楚的不同答案都值得听一听。</p>
    <footer>纸笔活动由家长核对，不计入平台独立答对率。原创新编，配合学校课本使用。</footer>
  </section>}
 </div>
}

