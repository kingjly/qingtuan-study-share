import {useEffect,useRef,useState} from 'react'
import {CloudOff,Lightbulb,PencilLine,RefreshCw,Sparkles} from 'lucide-react'
import {api,RequestError} from './api'
import {type Question} from './model'
import './practice-coach.css'

type RecordItem={
 id:string;kind:'judge'|'explain';state:string;level:number;answer:string;decision:string
 point:string;tip:string;note:string;revision:number
}
type Context={revision:number;enabled:boolean;available:boolean;remaining:number;reason:string;history:RecordItem[]}
type Props={
 draftInput?:{work:string;value:string};q:Question;epoch:string;enabled:boolean;offline:boolean;busy:boolean;shown:boolean;historyOnly?:boolean;onAsked?:(work:string)=>void
}

function canWrite(q:Question){
 // Paper, listening and speaking activities retain their existing self-check.
 return q.kind==='open'&&!q.dictation&&!q.poem&&!q.listen&&!q.deck&&!q.wordPicture&&
  (q.tutorSource||!/写字表|词语表|听写|看拼音写|看字认读|认读选练|字词回顾|跟读|自己拼读|节奏表演|看图说词/.test(q.skill))
}

function unavailable(note:string){
 if(/次数|上限|用完/.test(note))return '今天青团休息啦。'
 if(/未开启|未通过|权限|暂停|配置|额度|密钥/.test(note))return '青团暂时不能帮忙。'
 if(/变化|更新|恢复|刷新/.test(note))return '这道题有变化，请重新打开。'
 return '暂时没收到建议。'
}
function Feedback({entry}:{entry:RecordItem}){
 const judge=entry.kind==='judge'
 return <div className={'coach-note'+(entry.decision==='符合要求'?' coach-ok':'')}>
  <strong><Lightbulb size={20}/>{judge?entry.decision:entry.level===3?'青团讲一讲':entry.level===2?'换个例子':'换个想法'}</strong>
  {entry.point&&<p>{entry.point}</p>}
  {entry.tip&&entry.tip!==entry.point&&<p>{entry.tip}</p>}
 </div>
}

function History({entries,expand}:{entries:RecordItem[];expand:boolean}){
 if(!entries.length)return null
 return <details className="coach-history" open={expand||undefined}>
  <summary>{entries[0].kind==='judge'?'看之前的回答':'看之前的提示'}</summary>
  {entries.map(e=><div key={e.id}>
   {e.answer&&<p className="coach-original">当时的回答　{e.answer}</p>}
   {e.state!=='superseded'&&<Feedback entry={e}/>}
  </div>)}
 </details>
}

// The regular learning form is the only place where the child records completion.
// A coach request never submits a score, changes hint level, or advances the activity.
export function PracticeCoach(props:Props){
 const {q,enabled,historyOnly}=props
 if(q.kind==='speak'||(!enabled&&!q.hasCoach))return null
 if(q.kind==='open'&&!canWrite(q)&&!q.hasCoach)return null
 if(q.kind!=='open'&&!q.level&&!q.result)return null
 if((historyOnly||q.kind==='open'&&q.result)&&!q.hasCoach)return null
 return <Coach key={q.work+'-'+q.revision} {...props}/>
}

function Coach({q,epoch,enabled,offline,busy,shown,historyOnly=false,onAsked,draftInput}:Props){
 const judge=q.kind==='open'
 const level=judge?1:q.result?3:q.level
 const kind=judge?'judge':'explain'
 const [context,setContext]=useState<Context>()
 const [draft,setDraft]=useState<string>()
 useEffect(()=>{if(draftInput?.work===q.work){setDraft(draftInput.value.slice(0,350));edit(true)}},[draftInput,q.work])
 const [sending,setSending]=useState(false)
 const [failure,setFailure]=useState('')
 const [refresh,load]=useState(0)
 const [editing,edit]=useState(false)
 const field=useRef<HTMLTextAreaElement>(null)
 const posting=useRef(false)
 const alive=useRef(true)
 useEffect(()=>{alive.current=true;return()=>{alive.current=false}},[])
 useEffect(()=>{
  if((!q.hasCoach&&!refresh)||offline||sending)return
  let active=true
  let timer:number|undefined
  async function sync(){
   if(!active||posting.current)return
   clearTimeout(timer)
   if(document.hidden)return
   try{
    const next=await api<Context>('tutor/context/'+q.work)
    if(!active||posting.current)return
    if(next.revision!==q.revision){
     setContext({...next,available:false,reason:'这道题已更新。',history:[]})
     return
    }
    setContext(next);setFailure('')
    if(next.history.some(r=>r.state==='working'))timer=window.setTimeout(sync,1800)
   }catch{
    if(active&&!posting.current)setFailure('暂时没收到建议。')
   }
  }
  void sync()
  document.addEventListener('visibilitychange',sync)
  return()=>{active=false;clearTimeout(timer);document.removeEventListener('visibilitychange',sync)}
 },[q.hasCoach,q.work,q.revision,refresh,offline,sending])

 const previous=context?.history.filter(e=>judge&&e.kind===kind&&e.state==='superseded'&&e.answer)||[]
 const entries=context?.history.filter(e=>e.kind===kind&&e.state!=='superseded')||[]
 const answers=entries.filter(e=>!!(e.tip||e.point||e.decision)&&['ready','reviewed','draft'].includes(e.state))
 const last=entries[entries.length-1]
 const current=last&&(judge||last.level===level&&last.revision===q.revision)?last:undefined
 const feedback=current&&answers.includes(current)?current:undefined
 const text=draft??current?.answer??''
 const pending=sending||current?.state==='working'
 const readOnly=historyOnly||judge&&(!!q.result||shown||!q.selfRate||!canWrite(q))
 const unavailableNote=offline?'和家里的电脑断开了。':!enabled?'家长暂停了青团辅导。':
   context&&(!context.available||!context.remaining)?unavailable(context.reason||(!context.remaining?'次数用完':'暂停')):''
 const failed=failure||(current?.state==='failed'?unavailable(current.note):'')
 const manual=judge?'你也可以自己核对。':q.result||q.level>=3?'先看看题目的讲解吧。':'先试试上面的提示吧。'
 const showInput=judge&&!readOnly&&(!unavailableNote||!!draft)&&(!feedback||editing)
 const showFeedback=feedback&&(!editing||readOnly)
 const prior=[...previous,...answers.filter(e=>!showFeedback||e!==feedback)]
 const changed=text.trim()!==current?.answer
 const checking=!!q.hasCoach&&!context&&!failure&&!offline

 async function ask(){
  if(posting.current||pending||busy||readOnly||unavailableNote||checking||judge&&!text.trim())return
  posting.current=true
  setSending(true);setFailure('')
  try{
   // Sending the same work, revision and response reuses the existing server job.
   const value=text.trim()
   const r=await api<{id:string}>('tutor/ask',{epoch,work:q.work,revision:q.revision,mode:kind,level,answer:judge?value:''})
   onAsked?.(q.work)
   if(!alive.current)return
   const queued:RecordItem={kind,id:r.id,state:'working',level,answer:judge?value:'',decision:'',point:'',tip:'',note:'',revision:q.revision}
   setContext(prev=>({
    ...(prev??{revision:q.revision,enabled:true,available:true,remaining:1,reason:''}),
    history:[...(prev?.history||[]).filter(h=>h.id!==r.id),queued]
   }))
   edit(false);setDraft(undefined);load(v=>v+1)
  }catch(e){
   if(!alive.current)return
   setFailure(unavailable(e instanceof RequestError?e.message:''))
  }finally{
   posting.current=false
   if(alive.current)setSending(false)
  }
 }
 function rewrite(){
  setDraft(current?.answer||'');edit(true)
  requestAnimationFrame(()=>field.current?.focus())
 }
 if(readOnly&&!answers.length&&!pending&&!prior.length){
  if(!historyOnly)return null
  return <div role="status" className="coach-wait">{checking?'正在找之前的建议…':'还没有可查看的建议。'}{failure&&<button type="button" className="line" onClick={()=>load(v=>v+1)}>重新查看</button>}</div>
 }
 if(!judge&&unavailableNote&&!q.hasCoach&&!failure&&!pending)return null
 return <div className={'practice-coach'+(judge?' coach-write':' coach-explain')}>
  {showInput&&<label className="coach-input">
   <span><PencilLine size={20}/>{editing?'再写一次':'写下你的想法'}<small>也可以在纸上做</small></span>
   <textarea ref={field} aria-label="写下你的想法" value={text} rows={2} maxLength={350}
     placeholder="想请青团看看，就写在这里" autoComplete="off" spellCheck={false}
     disabled={pending||checking} onChange={e=>setDraft(e.target.value)}/>
  </label>}
  {judge&&!showInput&&current?.answer&&<p className="coach-original">我的回答　{current.answer}</p>}
  <div role="status" aria-live="polite">
   {showFeedback&&<Feedback entry={feedback}/>}
   {pending&&!failed&&!offline&&<p className="coach-wait"><Sparkles size={18}/>青团在想办法。{judge?'可以先自己核对。':'可以继续做题。'}</p>}
   {checking&&<p className="coach-wait">正在找之前的建议…</p>}
   {!readOnly&&(!pending||offline||failed)&&(unavailableNote||failed)&&<p className="coach-off">
    <CloudOff size={19}/><span>{unavailableNote||failed}{manual}</span>
   </p>}
  </div>
  {!readOnly&&!unavailableNote&&<div className="coach-controls">
   {failure&&<button type="button" className="line" onClick={()=>{setFailure('');load(v=>v+1)}}><RefreshCw size={17}/>查看进度</button>}
   {!pending&&!checking&&(!feedback||editing)&&<button type="button" className="soft" onClick={ask}
    disabled={busy||judge&&(!text.trim()||!!feedback&&!changed)}>
    <Sparkles size={18}/>{judge?editing?'再请青团看看':'请青团看看':level===3?'请青团讲一讲':level===2?'换个例子':'换个提示'}
   </button>}
   {showInput&&!pending&&!checking&&<small>发送到云端，请别写姓名和学校</small>}
   {judge&&showFeedback&&<button type="button" className="line" onClick={rewrite}><PencilLine size={18}/>我再改改</button>}
   {judge&&editing&&!pending&&<button type="button" className="line" onClick={()=>{setDraft(undefined);edit(false)}}>看上次建议</button>}
  </div>}
  <History entries={prior} expand={historyOnly&&!showFeedback}/>
 </div>
}

export function ReviewCoach({q,epoch}:{q:Question;epoch:string}){
 const [opened,setOpened]=useState(false)
 if(!q.hasCoach)return null
 return <details className="review-coach" onToggle={e=>setOpened(e.currentTarget.open)}>
  <summary>回顾青团的建议</summary>
  {opened&&<PracticeCoach q={q} epoch={epoch} enabled={false} busy={false} offline={false} shown historyOnly/>}
 </details>
}
