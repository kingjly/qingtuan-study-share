import {useEffect,useMemo,useRef,useState,type ReactNode} from 'react'
import {ArrowLeft,ArrowUpRight,BookOpen,Bookmark,BookmarkCheck,ChevronRight,Search,SquarePen,X} from 'lucide-react'
import {api} from './api'
import {message,type Subject} from './model'
import {Alert,Listen,Loading} from './ui'
import {Mascot,Picture,SubjectPic} from './Art'
import {StrokeGuide,ScratchPad} from './ToolboxInk'
import {MathBox,mathSample} from './ToolboxMath'
import {matchEnglish,pinyinIndex,pinyinSearch,sentenceFor,type Character,type English,type ToolboxData,type Word} from './toolboxSearch'
import './toolbox.css'
export {ScratchPad} from './ToolboxInk'

const subjects={c:'字词小词典',m:'数学动手屋',e:'英语随身查'}
const keys=Object.keys(subjects) as Subject[]
const hints={c:['没','两','蝌蚪','教','行','公园','长'],e:['pumpkin','秋天','short','giraffe','apple']}
const defaults={c:'没',e:'pumpkin'}
const marksKey='qingtuan:toolbox:stars:1'
type Book='c'|'e'
type Entry={sub:Book;term:string}
function getMarks():Entry[]{
 try{
  const data=JSON.parse(localStorage.getItem(marksKey)??'[]')
  return Array.isArray(data)?data.filter(m=>m&&['c','e'].includes(m.sub)&&typeof m.term==='string').slice(0,500):[]
 }catch{return []}
}
function start(raw:string){
 const match=/^([cme])(?:\/(.*))?$/.exec(raw.trim())
 return match?{sub:match[1] as Subject,term:match[2]||''}:
  {sub:/^[a-zA-Z]/.test(raw)?'e' as const:'c' as const,term:raw.trim()}
}
type BookmarkProps={marked:boolean;onMark:()=>void}
function Star({marked,onMark}:BookmarkProps){
 return <button type="button" className="tb-star" onClick={onMark} aria-pressed={marked}>
  {marked?<BookmarkCheck size={18}/>:<Bookmark size={18}/>}{marked?'已收藏':'收藏'}
 </button>
}
function LessonLink({data,id,label}:{data:ToolboxData;id:string;label?:string}){
 const item=data.lessons[id]
 return item?<a className="tb-link" href={'#lesson/'+id}>
  <BookOpen size={16}/>{item.book.endsWith('a')?'二上':'二下'} · {label||item.title}<ArrowUpRight size={16}/>
 </a>:null
}
function WordSound({term,word}:{term:string;word:Word}){
 return <Listen clip={{lang:'zh',src:word.src,text:term}} label="听读音" compact/>
}
function Related({ch,term,data,choose}:{ch:string;term:string;data:ToolboxData;choose:(w:string)=>void}){
 const entry=data.hanzi[ch]
 const [more,expand]=useState(false)
 const examples=entry.examples.filter(w=>w!==term)
 if(!examples.length)return null
 const visible=more?examples:examples.slice(0,3)
 return <div className="tb-examples">
  <h3>{entry.readings.length>1?'放进词里读一读':'组词听一听'}</h3>
  {visible.map(w=>{
   const word=data.words[w]
   return <div key={w} className="tb-word-line">
    <button type="button" onClick={()=>choose(w)}>
     <span><strong>{w}</strong><small>{word.py}</small></span><ChevronRight size={16}/>
    </button>
    <WordSound term={w} word={word}/>
    {word.note&&<p>{word.note}</p>}
   </div>
  })}
  {examples.length>3&&<button type="button" className="tb-quiet" onClick={()=>expand(!more)}>
    {more?'收起':'再看 '+(examples.length-3)+' 个词'}
  </button>}
 </div>
}
const labels={read:'会认',write:'会写',poly:'多音字'}
function Classes({data,entry}:{data:ToolboxData;entry:Character}){
 return <div className="tb-classes">
  {entry.classes.map(c=><div key={c.kind}>
   <strong className={'tb-kind-'+c.kind}>{labels[c.kind]}{c.kind==='poly'||entry.readings.length>1?' · '+c.py:''}</strong>
   <div>{c.ids.map(id=><LessonLink key={id} id={id} data={data} label={c.ids.length===1?c.name:undefined}/>)}</div>
  </div>)}
  {!entry.classes.length&&<p className="muted">组词里遇到的字，二年级字表没有单列。</p>}
 </div>
}
type DetailProps={data:ToolboxData;term:string;choose:(w:string)=>void}&BookmarkProps
function ChineseDetail({data,term,choose,...star}:DetailProps){
 const letters=Array.from(new Set(Array.from(term).filter(ch=>Object.hasOwn(data.hanzi,ch))))
 const [selected,pick]=useState('')
 const letter=letters.includes(selected)?selected:(letters.find(c=>data.hanzi[c].readings.length>1)??letters[0])
 const word=data.words[term]
 if(!letter)return <Nothing/>
 const entry=data.hanzi[letter]
 const multi=term.length>1
 const reading=word?.py.split(' ')[term.indexOf(letter)]
 return <div className="tb-grid">
  <section className="tb-panel tb-feature">
   <div className="between"><span className="tb-label">{multi?word?.lessons.length?'课内词语':'组词小卡':entry.readings.length>1?'多音字':'单字小卡'}</span>
    {(!multi||word)&&<Star {...star}/>}</div>
   {multi&&<>
    <div className="tb-title-word">
     <h2>{term}</h2>
     {word&&<><strong>{word.py}</strong><WordSound term={term} word={word}/></>}
    </div>
    {!word&&<p className="muted">还没有收录这个词的读音。点下面的字，单独查一查。</p>}
    {word?.note&&<p className="tb-note">{word.note}</p>}
    {word?.lessons.map(id=><LessonLink key={id} data={data} id={id}/>)}
    <div className="tb-breakdown" role="group" aria-label="选字看笔顺">
     {letters.map(c=><button type="button" key={c} aria-pressed={letter===c} onClick={()=>pick(c)}>{c}</button>)}
     <span>点字看笔顺</span>
    </div>
   </>}
   <div className="tb-hanzi">
    <strong>{letter}</strong>
    <div>{entry.readings.map(py=><div key={py}>
      <b>{py}</b>{py===reading&&entry.readings.length>1&&<small>本词</small>}
      {data.syllables[py]?<Listen compact label="听" clip={{src:data.syllables[py],text:py,lang:'zh'}}/>:<small>在词里听轻声</small>}
    </div>)}</div>
   </div>
   <Classes data={data} entry={entry}/>
   <Related key={letter} ch={letter} term={term} data={data} choose={choose}/>
  </section>
  <section className="tb-panel tb-writing">
   <div className="between"><h2><SquarePen size={22}/>写一写「{letter}」</h2><b>共 {entry.strokes} 画</b></div>
   <StrokeGuide key={letter} ch={letter}/>
   <p className="muted">换字会清掉练字格。字形和笔顺请对照课本。</p>
  </section>
 </div>
}
function Nothing(){
 return <section className="tb-panel tb-none"><Mascot/><h2>换个词试试</h2><p>课内小词典还没收录这个词。可以缩短一点再查。</p></section>
}
function Chinese({data,term,choose,...star}:DetailProps){
 const index=useMemo(()=>pinyinIndex(data),[data])
 const [limit,expand]=useState(16)
 if(/[一-鿿]/.test(term))return <ChineseDetail key={term} term={term} data={data} choose={choose} {...star}/>
 const hits=pinyinSearch(index,term)
 if(!hits.length)return <Nothing/>
 return <section className="tb-panel">
  <div className="between"><h2>选一个字词</h2><span className="muted">试试 liǎng 或 liang3</span></div>
  <div className="tb-matches">{hits.slice(0,limit).map(hit=>
   <button type="button" key={hit.term+hit.py} onClick={()=>choose(hit.term)}>
    <b>{hit.term}</b><small>{hit.py}</small>
   </button>)}</div>
  {limit<hits.length&&<button type="button" className="tb-quiet" onClick={()=>expand(limit+24)}>再看一些</button>}
 </section>
}
function Sentence({row}:{row:English}){
 return <div className="tb-sentence">
  <div><strong lang="en">{row.text}</strong><p>{row.translation}</p></div>
  <Listen clip={{...row,lang:'en'}} label="听句子"/>
 </div>
}
function Spelling({row,close}:{row:English;close:()=>void}){
 const dialog=useRef<HTMLDialogElement>(null)
 const [show,reveal]=useState(false)
 useEffect(()=>{
  const el=dialog.current!
  if(typeof el.showModal==='function')el.showModal()
  else el.setAttribute('open','')
  const closeOnBlur=()=>{if(document.hidden)close()}
  document.addEventListener('visibilitychange',closeOnBlur)
  return ()=>{
   document.removeEventListener('visibilitychange',closeOnBlur)
   el.close?.()
  }
 },[])
 return <dialog className="tb-spell" ref={dialog} aria-label="英语拼写自查" onCancel={close}>
  <div className="between"><h2>听一听，写一写</h2>
   <button type="button" onClick={close} aria-label="关闭拼写自查"><X/></button>
  </div>
  <p className="muted">自己练一练，写在下面或纸上，不计成绩。</p>
  <Listen clip={{lang:'en',src:row.src}} label="听单词"/>
  <ScratchPad/>
  {show?<div aria-live="polite">
   <h2 lang="en">{row.text}</h2><p>{row.translation}</p>
   <button type="button" className="tb-quiet" onClick={close}>核对好了</button>
  </div>:<button type="button" className="primary" onClick={()=>reveal(true)}>写好后核对</button>}
 </dialog>
}
function EnglishCard({row,data,...star}:{row:English;data:ToolboxData}&BookmarkProps){
 const [spelling,cover]=useState(false)
 const [done,check]=useState(false)
 const sentence=sentenceFor(data,row)
 const unit=data.sentences.filter(s=>s.lesson===row.lesson)
 return <section className="tb-panel tb-en-card">
  <div className="between"><LessonLink id={row.lesson} data={data}/><Star {...star}/></div>
  <div className="tb-en-face">
   {row.picture&&<Picture name={row.picture}/>}
   <div>
    <h2 lang="en">{row.text}</h2><p>{row.translation}</p>
    <Listen clip={{lang:'en',src:row.src}} label="听单词"/>
   </div>
  </div>
  <div className="tb-toggle">
   <button type="button" aria-haspopup="dialog" onClick={()=>{document.querySelectorAll('audio').forEach(a=>a.pause());cover(true)}}>盖住单词，试着写</button>
   <button type="button" aria-pressed={done} onClick={()=>check(!done)}>{done?'跟读完了，再来一次':'我跟读了'}</button>
  </div>
  {spelling&&<Spelling row={row} close={()=>cover(false)}/>}
  {sentence&&<><h3>放进句子里</h3><Sentence row={sentence}/></>}
  {unit.some(s=>s!==sentence)&&<details>
   <summary>同课句子</summary>
   {unit.filter(s=>s!==sentence).map(s=><Sentence key={s.src} row={s}/>)}
  </details>}
 </section>
}
function EnglishPage({data,term,lesson,choose,starFor}:{data:ToolboxData;term:string;lesson:string;choose:(s:string)=>void;starFor:(s:string)=>BookmarkProps}){
 const [limit,expand]=useState(16)
 const results=matchEnglish(data,term,lesson)
 const lemma=results[0]?.text
 const direct=results.filter(r=>r.text===lemma)
 const also=term?results.filter(r=>r.text!==lemma):results
 const related=data.english.filter(r=>r.text!==lemma&&r.lesson===direct[0]?.lesson)
 const options=also.length?also:related
 if(!direct.length)return <Nothing/>
 return <div className="tb-grid tb-en">
  <div>{direct.map(r=><EnglishCard key={r.text+r.translation} data={data} row={r} {...starFor(r.text)}/>)}</div>
  {!!options.length&&<section className="tb-panel">
   <h2>{also.length?(term?'还找到这些':'单元词卡'):'同单元的词'}</h2>
   <div className="tb-matches">{options.slice(0,limit).map(r=>
    <button type="button" key={r.text+r.translation} onClick={()=>choose(r.text)}>
     {r.picture&&<Picture name={r.picture}/>}<strong lang="en">{r.text}</strong><small>{r.translation}</small>
    </button>)}</div>
   {options.length>limit&&<button type="button" className="tb-quiet" onClick={()=>expand(limit+16)}>再看一些</button>}
  </section>}
 </div>
}
export default function Toolbox({onBack,initial='',entry}:{onBack:()=>void;initial?:string;entry?:(sub:Subject)=>ReactNode}){
 const first=start(initial)
 const [sub,select]=useState<Subject>(first.sub)
 const [query,put]=useState({c:first.sub==='c'?first.term:'',e:first.sub==='e'?first.term:''})
 const [math,calculate]=useState(first.sub==='m'?first.term:'')
 const [lesson,unit]=useState('')
 const [marks,setMarks]=useState(getMarks)
 const [saved,notify]=useState(true)
 const [open,starred]=useState(false)
 const [data,load]=useState<ToolboxData>(),[error,fail]=useState('')
 const [reload,again]=useState(0)
 const [mask,hide]=useState(false)
 const input=useRef<HTMLInputElement>(null)
 useEffect(()=>{
  let request=0
  function refresh(){
   const current=++request
   if(document.hidden){hide(true);return}
   fail('')
   api<ToolboxData>('toolbox').then(value=>{
    if(request===current){load(value);hide(false)}
   }).catch(e=>{if(request===current){load(undefined);hide(false);fail(message(e))}})
  }
  refresh()
  document.addEventListener('visibilitychange',refresh)
  return ()=>{request++;document.removeEventListener('visibilitychange',refresh)}
 },[reload])
 useEffect(()=>{
  function incoming(e:Event){
   const raw=(e as CustomEvent<unknown>).detail
   if(typeof raw!=='string'||!raw.trim())return
   const s=raw.trim().slice(0,50).replace(/[。！]$/,'')
   if(mathSample(s)||sub==='m'&&/\d/.test(s)){select('m');calculate(s);return}
   const next:Book=/[一-鿿]/.test(s)?sub==='e'?'e':'c':
    sub==='c'&&(/\d/.test(s)||!data?.english.some(w=>w.text.toLowerCase()===s.toLowerCase()))?'c':'e'
   select(next);put(v=>({...v,[next]:s}));unit('');starred(false)
  }
  window.addEventListener('qt:tool-query',incoming)
  return ()=>window.removeEventListener('qt:tool-query',incoming)
 },[sub,data])
 function choose(term:string){
  put(v=>({...v,[sub]:term}));starred(false)
  if(sub==='e')unit('')
 }
 function starFor(term:string):BookmarkProps{
  const marked=marks.some(m=>m.sub===sub&&m.term===term)
  return {marked,onMark(){
   if(sub==='m')return
   const next=(marked?marks.filter(m=>m.sub!==sub||m.term!==term):[{sub,term},...marks]).slice(0,500)
   setMarks(next)
   try{localStorage.setItem(marksKey,JSON.stringify(next));notify(true)}catch{notify(false)}
  }}
 }
 const fav=marks.filter(m=>m.sub===sub)
 const units=data?[...new Set(data.english.map(row=>row.lesson))].sort():[]
 const text=sub==='m'?'':query[sub].trim()
 const title=sub==='m'?'':text||(sub==='e'&&lesson?'':defaults[sub])
 return <div className={'tb-root '+sub}>
  <div className="between tb-head">
   <button type="button" className="back" onClick={onBack}><ArrowLeft size={20}/>返回</button>
   <h1>随手查</h1>
   {data&&!mask&&entry?.(sub)}
   {!entry&&<span className="tb-motto"><Mascot size={42} happy/>查一查，试一试</span>}
  </div>
  <div className="tb-subjects" role="group" aria-label="选择小工具">{keys.map(k=>
   <button type="button" className={k} key={k} aria-pressed={sub===k} onClick={()=>{select(k);starred(false)}}>
    <SubjectPic sub={k}/><span>{subjects[k]}</span>
   </button>)}</div>
  {error?<Alert msg={error} retry={()=>again(n=>n+1)}/>:!data?<Loading/>:
   <div className="tb-contents" hidden={mask}>
    <div hidden={sub!=='m'}><MathBox key={math} query={math}/></div>
    {sub!=='m'&&<>
     <div className="tb-search">
      <form onSubmit={e=>{e.preventDefault();input.current?.blur();starred(false)}}>
       <div><input type="text" autoComplete="off" spellCheck={false} ref={input} maxLength={50} enterKeyHint="search"
        placeholder={sub==='c'?'输入汉字、词语或拼音':'输入英文或中文，例如 南瓜'}
        aria-label={sub==='c'?'查汉字、词语或拼音':'查英文或中文'}
        value={query[sub]} onChange={e=>choose(e.target.value)}/>
        {query[sub]&&<button type="button" aria-label="清空搜索" onClick={()=>{choose('');input.current?.focus()}}><X size={21}/></button>}
       </div>
       <button type="submit" className="tb-go"><Search size={21}/>查一查</button>
      </form>
      {sub==='e'&&<select aria-label="按英语单元查" value={lesson} onChange={e=>{choose('');unit(e.target.value)}}>
       <option value="">全部英语课</option>
       {units.map(id=><option key={id} value={id}>{data.lessons[id].book.endsWith('a')?'二上':'二下'} · {data.lessons[id].title}</option>)}
      </select>}
      <button type="button" aria-expanded={open} className="tb-stars" onClick={()=>starred(!open)}><Bookmark size={18}/>我的收藏 {fav.length||''}</button>
     </div>
     <div className="tb-quick" aria-label={open?'收藏列表':'试试这些词'}>
      {open&&!fav.length?<span className="muted">点词卡上的“收藏”，就能在这台设备找到它。</span>:
       (open?fav.map(m=>m.term):hints[sub]).map(t=>
        <button type="button" key={t} aria-pressed={title===t} onClick={()=>choose(t)}>{t}</button>)}
     </div>
     {!saved&&<p role="status" className="muted">设备未允许保存，收藏只在本次打开时有效。</p>}
     {sub==='c'?<Chinese data={data} term={title} choose={choose} {...starFor(title)}/>:
      <EnglishPage data={data} term={title} lesson={lesson} choose={choose} starFor={starFor}/>}
    </>}
   </div>}
 </div>
}
