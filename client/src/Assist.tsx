import {useEffect,useRef,useState} from 'react'
import {BookOpenCheck,Check,ChevronDown,ChevronUp,Mic,PenLine,Send,Square,Volume2,MessagesSquare,Search,AudioLines} from 'lucide-react'
import {api,identifier} from './api'
import {message,type Question,type Home} from './model'
import {Ink} from './Ink'
import {Microphone,Reader,useReader,quiet,target,audioLanguage,type Access,type Language} from './Voice'
import {Listen} from './ui'

type Props=Access&{q:Question;update:(q:Question)=>void;fill:(v:string,index:number)=>string;quiz?:boolean}
const digit='零一二三四五六七八九'
function numberValue(raw:string):string{
 const s=raw.replaceAll('两','二').replaceAll('〇','零').replace(/[０-９]/g,x=>String.fromCharCode(x.charCodeAt(0)-65248))
 if(/^\d{1,5}$/.test(s))return String(Number(s))
 if(/^[零一二三四五六七八九]{1,5}$/.test(s))return String(Number([...s].map(x=>digit.indexOf(x)).join('')))
 const m=s.match(/^([一二三四五六七八九]百)?零?([一二三四五六七八九]?十)?([一二三四五六七八九]?)$/)
 if(!m||!s||s==='零')return ''
 return String((m[1]?digit.indexOf(m[1][0])*100:0)+(m[2]?(m[2].length===1?1:digit.indexOf(m[2][0]))*10:0)+(m[3]?digit.indexOf(m[3]):0))
}
export function numericChoices(text:string){
 return [...new Set((text.match(/[零〇一二三四五六七八九两十百]+|[0-9０-９]+/g)||[]).map(numberValue).filter(Boolean))]
}

function Entry(p:Access&{kind:'zh'|'en'|'math';useText:(t:string,i:number)=>string;label:string;tool?:boolean}){
 const [draft,put]=useState(''),[note,say]=useState(''),[index,select]=useState(0)
 const [lang,choose]=useState<Language>(p.kind==='en'?'en':'zh')
 const numeric=p.q?.kind==='number'||p.q?.kind==='parts'&&!p.q.fields?.[index]?.options.length
 const numbers=numeric?numericChoices(draft):[]
 const [picked,pick]=useState('')
 const parts=p.q?.fields
 function change(t:string){put(t);say('');pick('')}
 const value=numeric?(picked|| (numbers.length===1?numbers[0]:'')):draft.trim()
 return <>
  <Ink {...p} put={change} allowKeep={p.q?.kind==='open'} kind={p.kind}/>
  <div className="qt-row"><b>说一说</b><select aria-label="口述语言" value={lang} onChange={e=>choose(e.target.value as Language)}><option value="zh">普通话</option><option value="en">英语</option></select></div>
  <Microphone {...p} lang={lang} put={change}/>
  <div className="qt-field"><label>{p.tool?'要查的内容':'我的文字'}<input type="text" maxLength={200} autoComplete="off" autoCorrect="off" spellCheck={false} placeholder="可以用键盘的话筒，先核对再确认" value={draft} onChange={e=>change(e.target.value)}/></label>
  {parts&&<select aria-label="填到哪一处" value={index} onChange={e=>select(Number(e.target.value))}>{parts.map((f,i)=><option key={i} value={i}>第 {i+1} 处 · {f.label}</option>)}</select>}
  {numeric&&!!draft&&<div className="qt-row">
   <strong>{numbers.length>1?'选一个数字':numbers.length?'我听到的数':'请说一个不超过五位的数'}</strong>
   {numbers.map(n=><button type="button" key={n} aria-pressed={n===value} onClick={()=>pick(n)}>{n}</button>)}
  </div>}
  <button type="button" className="qt-yes" disabled={p.disabled||!value} onClick={()=>say(p.useText(value,index))}><Check/>{p.label}</button>
  {note&&<small role="status">{note}</small>}</div>
 </>
}

type Turn={ask:string;reply:string;ticket:string;cloud:boolean;audio?:string}
function Talk(p:Props&{visible:boolean}){
 const {q,home,disabled,update}=p
 const [turns,add]=useState<Turn[]>([]),[draft,change]=useState(''),[busy,wait]=useState(false),[note,say]=useState('')
 const [lang,choose]=useState<Language>(q.lesson.startsWith('e')?'en':'zh')
 const [id]=useState(identifier),reader=useReader(),generation=useRef(0)
 const alive=useRef(true),lock=useRef(false),input=useRef<HTMLTextAreaElement>(null)
 const [pending,setPending]=useState(false)
 useEffect(()=>{alive.current=true;return()=>{alive.current=false;generation.current++;reader.stop()}},[])
 const latest=turns.at(-1)
 const enabled=!!home.assist?.dialogue
 const marks=!q.result&&!q.level&&q.kind!=='open'&&q.kind!=='speak'
 function stop(){generation.current++;reader.stop();setPending(false)}
 useEffect(()=>{if(!p.visible)stop()},[p.visible])
 async function ask(){
  if(busy||disabled||lock.current||!draft.trim())return
  stop();quiet();lock.current=true
  const n=generation.current
  const text=draft.trim()
  wait(true);say('')
  try{
   const out=await api<Turn&{question:Question}>('assist/dialogue',{...target(p),text,conversation:id,request:identifier(),lang,cloud:enabled})
   if(!alive.current)return
   update(out.question)
   add(t=>[...t.slice(-4),{...out,ask:text}]);change(v=>v.trim()===text?'':v)
   if(n===generation.current&&!document.hidden)reader.play(out.reply)
  }catch(e){if(alive.current)say(message(e))}
  finally{lock.current=false;if(alive.current)wait(false)}
 }
 async function speech(){
  if(!latest||pending)return
  stop()
  if(latest.audio){reader.play('',latest.audio);return}
  const n=generation.current
  setPending(true);say('')
  try{
   const res=await api<{audio:string}>('assist/speak',{...target(p),ticket:latest.ticket,lang:audioLanguage(latest.reply)})
   if(alive.current&&generation.current===n&&!document.hidden){
    const src='data:audio/mpeg;base64,'+res.audio
    add(arr=>arr.map(t=>t.ticket===latest.ticket?{...t,audio:src}:t))
    reader.play('',src)
   }
  }catch(e){if(alive.current&&generation.current===n)say(message(e))}
  finally{if(alive.current&&generation.current===n)setPending(false)}
 }
 return <div className="qt-talk">
  <div className="qt-row"><b><MessagesSquare/>和青团聊这道题</b>
   <select aria-label="对话语言" value={lang} onChange={e=>choose(e.target.value as Language)}><option value="zh">普通话</option><option value="en">英语</option></select></div>
  {turns.length>1&&<details><summary>看看前面的对话</summary>{turns.slice(0,-1).map(t=><div className="qt-line" key={t.ticket}><small>我说　{t.ask}</small><p>{t.reply}</p></div>)}</details>}
  {latest&&<div className="qt-say" role="status"><small>我说　{latest.ask}</small>
   <p><b>{latest.cloud?'青团':'课内提示'}</b>　{latest.reply}</p>
   <div className="qt-row">
    {reader.reading||pending?<button type="button" onClick={stop}><Square/>{pending?'取消播放':'停止播放'}</button>:<>
     <button type="button" onClick={()=>reader.play(latest.reply,latest.audio)}><Volume2/>再听一遍</button>
     {home.assist?.speak&&!latest.audio&&<button type="button" disabled={busy||disabled} onClick={speech}><AudioLines/>发送这句云端朗读</button>}</>}
   </div>{reader.note&&<small>{reader.note}</small>}</div>}
  <textarea ref={input} aria-label="对青团说" value={draft} rows={2} maxLength={200} onChange={e=>change(e.target.value)}
   placeholder={latest?'接着问，或者说说你想到的办法':'例如，我该先看哪里？'} />
  <Microphone {...p} disabled={disabled||!p.visible} lang={lang} onStart={stop} put={t=>{change(t);input.current?.focus()}}/>
  {!latest&&!draft&&<button type="button" className="qt-example" onClick={()=>change('我该先看哪里？')}>我该先看哪里？</button>}
  <small>{enabled?'只发送本题和最近三轮对话，请不要说姓名或学校。':'现在用课内提示。开启 AI 对话后可以按你的问题讲解。'}{marks?'听到解题提示会记作有帮助。':''}</small>
  <div className="qt-row"><button type="button" className="qt-yes" disabled={!draft.trim()||busy||pending||disabled} onClick={ask}><Send/>{busy?'正在想…':enabled?latest?'确认追问':'确认提问':latest?'继续看提示':'确认看提示'}</button>
   {busy&&<button type="button" onClick={stop}>只看文字</button>}</div>
  {note&&<small role="alert">{note}</small>}
 </div>
}

function Lookup(p:Props){
 const [term,type]=useState(''),[card,show]=useState<{text:string;title:string;src?:string}>(),[confirm,check]=useState(false)
 const [note,say]=useState(''),[busy,wait]=useState(false)
 async function find(){
  wait(true);say('');show(undefined)
  try{
   const r=await api<{confirm?:boolean;card?:typeof card;question?:Question;guide?:boolean}>('assist/lookup',{...target(p),query:term,confirm})
   check(!!r.confirm)
   if(r.question)p.update(r.question)
   show(r.card)
   if(r.guide)say(r.question?.hint||'这是本题的答案，先试试解题提示吧。')
  }catch(e){say(message(e))}
  finally{wait(false)}
 }
 return <div className="qt-field">
  <label>随手查<input maxLength={32} disabled={busy} placeholder="试试 没有、pumpkin 或 6×7" value={term} onChange={e=>{type(e.target.value);check(false);show(undefined);say('')}} onKeyDown={e=>{if(e.key==='Enter'&&!confirm&&term.trim())void find()}}/></label>
  {confirm?<div className="qt-row qt-ask"><small>看了提示，这题会记作有帮助。要看吗？</small>
   <button type="button" onClick={()=>check(false)}>先自己想</button>
   <button type="button" disabled={busy||p.disabled} className="qt-yes" onClick={find}>看提示</button></div>:
   <button type="button" className="qt-yes" onClick={find} disabled={!term.trim()||busy||p.disabled}><Search/>查一查</button>}
  {card&&<div className="qt-say"><b>{card.title}</b>　{card.text}<Reader text={card.title} src={card.src}/></div>}
  {note&&<small role="status">{note}</small>}
 </div>
}

export function AssistantBar(p:Props){
 const [tab,open]=useState(''),[seen,keep]=useState<string[]>([])
 const {q,quiz}=p
 const locked=quiz||q.paper&&!q.result||p.home.assist?.mode==='quiz'&& !q.result
 const kind=q.lesson.startsWith('m')?'math':q.lesson.startsWith('e')?'en':'zh'
 const canFill=!locked&&!q.result&&q.level<3
 const choices=[
  ['input',locked?'草稿':canFill?'写或说':'草稿',PenLine],
  ...(!locked?[['look','随手查',BookOpenCheck],['chat','问青团',MessagesSquare]] as const:[])
 ] as const
 function toggle(name:string){quiet();open(t=>t===name?'':name);keep(arr=>arr.includes(name)?arr:[...arr,name])}
 return <div className="qt-assist">
  <div className="qt-toolbar">
   {choices.map(([key,label,Icon])=><button key={key} type="button" onClick={()=>toggle(key)} aria-expanded={tab===key}><Icon/>{label}{tab===key?<ChevronUp/>:<ChevronDown/>}</button>)}
   {!locked&&!q.readQuestion&&!q.listen&&!q.dictation&&<Reader text={q.prompt} label="读题"/>}
   {locked&&<small>独立作答 · 交卷后可以查</small>}
  </div>
  {seen.includes('input')&&<div hidden={tab!=='input'} className="qt-fold">
    {canFill?<Entry {...p} disabled={p.disabled||tab!=='input'} kind={kind} label={q.kind==='open'?'放入我的想法':q.kind==='speak'?'核对这句话':'填到题目里'} useText={p.fill}/>:
     <Ink {...p} protected={!!locked} allowKeep={!quiz&&q.kind==='open'}/>}
  </div>}
  {tab==='look'&&!locked&&<div className="qt-fold"><Lookup {...p}/></div>}
  {seen.includes('chat')&&!locked&&<div hidden={tab!=='chat'} className="qt-fold"><Talk {...p} visible={tab==='chat'}/></div>}
 </div>
}
export function ToolEntry({home,initial}:{home:Home;initial?:string}){
 const [open,set]=useState(false)
 return <div className="qt-assist qt-tool-input">
  <button type="button" aria-expanded={open} onClick={()=>set(!open)}><PenLine/><Mic/>手写或语音查一查 {open?<ChevronUp/>:<ChevronDown/>}</button>
  {open&&<div className="qt-fold"><Entry home={home} tool kind={initial==='e'?'en':initial==='m'?'math':'zh'} label="确认查询" useText={value=>{
   window.dispatchEvent(new CustomEvent('qt:tool-query',{detail:value}));set(false);return ''
  }}/></div>}
 </div>
}
