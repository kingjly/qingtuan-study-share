import {useState,useEffect,useRef,type FormEvent} from 'react'
import { LockKeyhole,Check,Save,BookOpenCheck,UserRound,ClipboardList,ChartColumn,Settings2,Plus,Trash2,CalendarDays } from 'lucide-react'
import {ParentTutor,TutorLink} from './ParentTutor'
import {Training,TrainingReport} from './Training'
import {Settings} from './Settings'
import ParentReport,{validDate} from './ParentReport'
import {type Catalog,type Gate,type Subject,type Home,type Plan,type Stage,stages,stagekeys,go,subjects,subkeys,message,group,offset,dateText} from './model'
import {api} from './api'
import {Alert,Loading,Back} from './ui'

type FamilyProps={gate:Gate;reload:()=>void;catalog:Catalog;day:string;home:Home;route:string[]}
type Position={subject:Subject;lesson:string;caption:string;version:string}
type Status='match'|'different'|'unknown'
type Overview={day:string;positions:Partial<Record<Subject,Position>>;books:{book:string;edition:string;status:Status}[];local:boolean;version:string}
type ProgressProps={catalog:Catalog;overview:Overview;renew:()=>void}
const labels:Record<Status,string>={unknown:'等实书核对',match:'已与课本对上',different:'与课本有差异'}

import {TeacherSheet} from './Literacy'
export function Pick({catalog,sub,book,lesson,onBook,onLesson,empty=false}:{catalog:Catalog;sub:Subject;book:string;lesson:string;onBook:(b:string)=>void;onLesson:(s:string)=>void;empty?:boolean}){
 const list=catalog.lessons.filter(l=>l.book===book)
 const byUnit=group(list,l=>l.unit)
 return <div className="pick">
 <label>教材<select value={book} onChange={e=>onBook(e.target.value)}>{['a','b'].map(k=><option key={k} disabled={!catalog.lessons.some(l=>l.book===sub+k)} value={sub+k}>{catalog.books[sub+k].name} · {catalog.books[sub+k].edition}</option>)}</select></label>
 <label>{empty?'学校学到':'课次'}<select value={lesson} onChange={e=>onLesson(e.target.value)}>
   {empty&&<option value="">暂未设置</option>}
   {Object.entries(byUnit).map(([u,ls])=><optgroup label={u} key={u}>{ls.map(l=><option key={l.id} value={l.id}>{l.title}</option>)}</optgroup>)}
 </select></label>
 </div>
}
function PositionRow({sub,catalog,overview,renew}:ProgressProps&{sub:Subject}){
 const prev=overview.positions[sub]
 const cur=catalog.lessons.find(l=>l.id===prev?.lesson)
 const [book,select]=useState(cur?.book||sub+'a')
 const [lesson,choose]=useState(cur?.id||'')
 const verification=overview.books.find(v=>v.book===book&&v.edition===catalog.books[book].version)?.status||'unknown'
 const [status,verify]=useState<Status>(verification)
 const [msg,set]=useState(''),[err,fail]=useState(''),[busy,wait]=useState(false)
 const list=catalog.lessons.filter(l=>l.book===book)
 const byUnit=group(list,l=>l.unit)
 const units=Object.keys(byUnit)
 function pickBook(b:string){
  select(b);choose(b===cur?.book?cur.id:'')
  verify(overview.books.find(v=>v.book===b&&v.edition===catalog.books[b].version)?.status||'unknown')
  set('')
 }
 async function save(){
  wait(true);fail('');set('')
  try{
   const other=!!prev&&!prev.lesson.startsWith(book)&&!lesson
   await api('parent/book',{book,status,lesson:status==='different'||other?null:lesson})
   if(status==='different')choose('')
   set(other||status==='different'&&prev&&!prev.lesson.startsWith(book)?'教材已保存，原进度保留':subjects[sub]+'已保存');renew()
  }catch(e){fail(message(e))}finally{wait(false)}
 }
 return <section className={'parent-panel '+sub}>
   <div className="between"><h2>{subjects[sub]}</h2><span className="muted">{catalog.books[book].verify}</span></div>
   {cur&&<p className="active-class">当前 · {catalog.books[cur.book].name}　{cur.title}</p>}
   {prev&&!cur&&<div className="alert">旧目录中的《{prev.caption}》无法自动对应。请重新选择，原记录保留。</div>}
   <Pick catalog={catalog} sub={sub} book={book} lesson={lesson} onBook={pickBook} onLesson={v=>{choose(v);set('')}} empty/>
   <details>
    <summary>核对教材 · {labels[status]}</summary>
    <div className="verify">
      <p>请对照课本目录。{sub==='e'&&book==='eb'?'这册按 8 个单元制作。另一个 10 单元版本请标记有差异。':''}</p>
      {units.map(u=><div key={u}><b>{u}</b><div>{byUnit[u].filter(l=>l.title!==u).map(l=>l.title).join('、')}</div></div>)}
      <label>对照结果<select value={status} onChange={e=>{verify(e.target.value as Status);set('')}}>{Object.entries(labels).map(([key,v])=><option key={key} value={key}>{v}</option>)}</select></label>
    </div>
   </details>
   {cur&&cur.book!==book&&!lesson&&<p className="muted">只保存这册的核对结果，保留原课堂位置。选定课次后可以换册。</p>}
   {status==='different'&&<p className="muted">保存后暂停按这册安排课堂复习，保留所有学习记录。</p>}
   <Alert msg={err}/>
   <div className="between"><small role="status">{msg}</small><button className="soft" onClick={save} disabled={busy}><Save size={18}/>保存{subjects[sub]}进度</button></div>
 </section>
}
export function Progress(props:ProgressProps){
 return <><h1>课堂进度</h1><p className="muted">分别保存三科进度。孩子自己选课时，这里的位置保持不变。</p>
 {subkeys.map(s=><PositionRow key={s} {...props} sub={s}/>)}</>
}
export function Family({gate,reload,catalog,day,home,route}:FamilyProps){
 const [overview,set]=useState<Overview>()
 const [err,fail]=useState('')
 function renew(){fail('');api<Overview>('parent/overview').then(set).catch(e=>fail(message(e)));reload()}
 useEffect(renew,[day,route[1]])
 const tool=route[1]||'report'
 const nav=[['report','学习简报',ChartColumn],['tasks','安排任务',ClipboardList],['progress','课堂进度',BookOpenCheck],['settings','家庭设置',Settings2]] as const
 // Leaving the parent route discards the tab key immediately, including while offline.
 function logout(){go('today')}
 return <main className="family">
  <header className="family-head"><b><UserRound size={21}/>家长中心</b>
    <button className="line" onClick={logout}><LockKeyhole size={18}/>锁定并返回学堂</button></header>
  <nav className="parent-nav" aria-label="家长功能">{nav.map(([key,name,Icon])=><a key={key} href={'#parent/'+key} aria-current={tool===key?'page':undefined}><Icon size={20}/>{name}</a>)}</nav>
  <Alert msg={err} retry={renew}/>
  {gate.local&&tool==='progress'&&!Object.keys(overview?.positions||{}).length&&<a className="new-family" href="#parent/settings"><Settings2 size={20}/>要连接手机或平板？到家庭设置开启家庭访问</a>}
  {overview&&tool==='settings'&&<TutorLink from={tool}/>}
  {overview?tool==='ai'?<ParentTutor catalog={catalog} gate={gate} route={route} home={home} key={route.join('/')+gate.epoch}/>:tool==='training'?<Training catalog={catalog} route={route.slice(1)} home={home} key={route.join('/')+gate.epoch}/>:
    tool==='skills'?<TrainingReport catalog={catalog} gate={gate}/>:
    tool==='progress'?<Progress overview={overview} catalog={catalog} renew={renew}/>:
    tool==='tasks'?<Assignments overview={overview} catalog={catalog} choices={route} renew={renew} today={day} key={route.slice(2).join('/')+day}/>:
    tool==='settings'?<Settings gate={gate} reload={reload} day={day}/>:
    <ParentReport route={route} key={route.slice(1,5).join('/')+day} day={day} catalog={catalog} home={home}/>:<Loading/>}
 </main>
}

type Outline={track?:string;body?:string;fields?:{label:string}[];challenge?:boolean;kind:string;prompt:string;skill:string}
function Assignments({catalog,overview,today,choices,renew}:ProgressProps&{today:string;choices:string[]}){
 const tomorrow=offset(today,1)
 const max=offset(today,30)
 const s0=subkeys.find(s=>s===choices[3])||'c'
 const date=validDate(choices[2])&&choices[2]>=today&&choices[2]<=max?choices[2]:today
 const initial=(s:Subject)=>catalog.lessons.find(l=>l.id===overview.positions[s]?.lesson)||catalog.lessons.find(l=>l.subject===s)!
 const [day,when]=useState(date)
 const [sub,subject]=useState<Subject>(s0)
 const [book,select]=useState(initial(s0).book)
 const [lesson,choose]=useState(initial(s0).id)
 const [stage,change]=useState<Stage>('review')
 const [amount,num]=useState(5)
 const [indices,custom]=useState<number[]|null>(null)
 const [repeat,again]=useState(false)
 const [note,say]=useState('')
 const [plan,setPlan]=useState<Plan[]>()
 const [outline,list]=useState<Outline[]>()
 const [error,fail]=useState('')
 const [notice,inform]=useState('')
 const [busy,wait]=useState(false)
 const [deleting,confirm]=useState('')
 const [round,refresh]=useState(0)
 const notices=useRef<HTMLDivElement>(null)
 useEffect(()=>{if(error||notice)notices.current?.scrollIntoView({block:'nearest'})},[error,notice])
 const current=catalog.lessons.find(l=>l.id===lesson)!
 const count=current.stages[stage]
 const limit=indices?.length??Math.min(count,amount)
 const selected=indices??Array.from({length:limit},(_,i)=>i)
 const spoken=outline?.flatMap((v,i)=>v.kind==='speak'?[i]:[])||[]
 function toggle(i:number){
    custom(selected.includes(i)?selected.filter(n=>n!==i):[...selected,i].sort((a,b)=>a-b))
    again(false);inform('')
 }
 const diff=overview.books.some(v=>v.book===book&&v.edition===catalog.books[book].version&&v.status==='different')
 const hasPosition=!!overview.positions[sub]
 const out=hasPosition&&lesson>overview.positions[sub]!.lesson
 useEffect(()=>{
   let active=true
   list(undefined)
   api<Outline[]>('parent/lesson/'+lesson+'?stage='+stage).then(v=>{if(active)list(v)}).catch(e=>{if(active)fail(message(e))})
   return ()=>{active=false}
 },[lesson,stage,round])
 useEffect(()=>{
   let active=true
   setPlan(undefined);confirm('')
   const fetchList=()=>api<Plan[]>('parent/tasks?day='+day).then(v=>{if(active)setPlan(v)}).catch(e=>{if(active)fail(message(e))})
   void fetchList()
   const interval=setInterval(()=>{if(!document.hidden)void fetchList()},15000)
   return ()=>{active=false;clearInterval(interval)}
 },[day,round])
 function pick(d:string){
   if(!validDate(d)||d<today||d>max)return
   when(d);inform('');fail('');again(false)
 }
 function update(l:string,k=stage){choose(l);change(k);custom(null);num(k==='preview'||k==='extend'?catalog.lessons.find(v=>v.id===l)!.stages[k]:5);inform('');again(false)}
 function selectSub(s:Subject){
   subject(s);select(initial(s).book);update(initial(s).id)
 }
 function load(){refresh(k=>k+1);renew()}
 async function schedule(e:FormEvent){
  e.preventDefault()
  if(busy||!limit||!plan)return
  wait(true);fail('');inform('')
  try{
    const added=await api<Plan>('parent/tasks',{day,lesson,stage,amount:limit,indices,note:note.trim(),repeat})
    const same=plan.some(t=>t.id===added.id)
    inform((same?'已更新同一份安排，进度保留。':'已安排 '+dateText(day)+' 的'+subjects[sub]+stages[stage]+'。')+(repeat?'已单独新开一轮。':''))
    say('');again(false);load()
  }catch(e){fail(message(e))}
  finally{wait(false)}
 }
 async function cancel(id:string){
  if(busy)return
  wait(true);fail('');inform('')
  try{
   await api('parent/tasks/'+encodeURIComponent(id),undefined,'DELETE')
   confirm('');inform('已取消这项家长安排，保留已完成的练习。');load()
  }catch(e){fail(message(e))}
  finally{wait(false)}
 }
 const names:Record<string,string>={speak:'跟读',open:'自查',number:'填数',choice:'选择',order:'排序',parts:'组合'}
 return <div className="assignments">
   <div className="between"><h1>安排任务</h1><span className="muted">孩子首页优先显示</span></div>
   <div className="task-date between">
    <div className="tabs">
     <button aria-pressed={day===today} onClick={()=>pick(today)}>今天</button>
     <button aria-pressed={day===tomorrow} onClick={()=>pick(tomorrow)}>明天</button>
    </div>
    <label className="calendar"><CalendarDays size={18}/>{dateText(day)}
      <input aria-label="任务日期" type="date" min={today} max={max} value={day} onChange={e=>pick(e.target.value)}/>
    </label>
   </div>
   <TutorLink from="tasks" lesson={lesson} day={day} amount={Math.min(limit||5,12)}/>
   <a className="train-link" href={'#parent/training/'+sub+'//'+day}><Plus size={20}/>布置跨课专项<span>挑选口诀、字词和题型 →</span></a>
   <section className="parent-panel arranged">
    <h2>已安排{plan?' · '+plan.length+' 项':''}</h2>
    {!plan?!error&&<Loading/>:plan.length===0?<p className="muted">这天还没有家长任务。可以在下方选一课。</p>:
     plan.map(t=>{
      const s=t.lesson[0] as Subject
      return <div key={t.id} className={'planned '+s}>
       <div className="between"><strong>{subjects[s]} · {t.caption}</strong>
         <button className="line delete" aria-label={'取消安排 '+t.caption} disabled={busy} onClick={()=>confirm(t.id)}><Trash2 size={17}/>取消</button></div>
       <span>{t.training?'专项训练':stages[t.stage]}{t.cycle?t.training?' · 单独重练':' · 重练第 '+t.cycle+' 轮':''}{!!t.paused&&' · '+t.paused+' 项暂缓'}　{t.missing?'课程已变，需重选':t.done+' / '+t.total+' 项已完成'}</span>
       {t.note&&<p className="muted">{t.note}</p>}
       {t.tutorDoc&&<a className="ai-anchor" href={'#parent/ai/doc/'+t.tutorDoc}>回看题目和依据</a>}
       {deleting===t.id&&<div className="confirm-box"><p>取消这项家长安排？已有的作答会保留。</p>
        <div className="buttons"><button className="soft" onClick={()=>confirm('')}>保留</button>
         <button className="line delete" disabled={busy} onClick={()=>cancel(t.id)}>确认取消</button></div>
       </div>}
      </div>
     })}
   </section>
   <div ref={notices}><Alert msg={error} retry={()=>{fail('');load()}}/>
   {notice&&<div className="saved" role="status"><Check size={19}/>{notice}</div>}</div>
   <form className={'parent-panel arrangement '+sub} onSubmit={schedule}>
    <div className="between"><h2>添加任务</h2>
    <div className="tabs" aria-label="学科">{subkeys.map(s=><button type="button" aria-pressed={sub===s} onClick={()=>selectSub(s)} key={s}>{subjects[s]}</button>)}</div></div>
    <Pick sub={sub} catalog={catalog} book={book} lesson={lesson} onBook={b=>{select(b);update(catalog.lessons.find(l=>l.book===b)!.id)}} onLesson={v=>update(v)}/>
    <p className="muted">{current.goal}</p>
    {!diff&&!out&&<a className="ai-anchor" href={'#parent/ai/new/lesson/'+lesson+'/'+day+'/'+Math.min(limit||5,12)}>按这课出一组新题 →</a>}
    {diff&&<p className="warm">这册已标记与实书有差异。手动布置前请先核对课次。</p>}
    {out&&stage!=='preview'&&<p className="warm">这课在当前课堂进度之后。若想提前看看，可选课前预习。</p>}
    <div className="pick">
      <label>学习内容<select value={stage} onChange={e=>update(lesson,e.target.value as Stage)}>{stagekeys.map(k=>
       <option key={k} value={k}>{stages[k]} · 共 {current.stages[k]} 项</option>)}</select></label>
      <label>学习量<select value={indices?'custom':limit} onChange={e=>{custom(null);num(Number(e.target.value));inform('')}}>
       {indices&&<option disabled value="custom">手选 {indices.length} 项</option>}{Array.from({length:count},(_,i)=>
       <option key={i} value={i+1}>{i+1===count?'全部 ':'前 '}{i+1} 项</option>)}</select></label>
    </div>
    <details><summary>预览与挑选 · 已选 {limit} / {count} 项</summary>
     {outline?<><div className="buttons">
      <button type="button" className="soft" onClick={()=>{custom(null);num(count)}}>全选</button>
      {outline.some(q=>q.track)&&<button type="button" className="soft" onClick={()=>custom(outline.flatMap((q,i)=>q.track?[i]:[]))}>只选上册专项</button>}
      {outline.some(q=>q.challenge)&&<button type="button" className="soft" onClick={()=>custom(outline.flatMap((q,i)=>q.challenge?[i]:[]))}>只选挑战题</button>}
      {spoken.length>0&&<button type="button" className="soft" onClick={()=>custom(spoken)}>只选跟读</button>}
      <button type="button" className="line" onClick={()=>custom([])}>清空选择</button>
     </div>
     <ol className="outline">{outline.map((a,i)=><li key={i}>
       <label className="check"><input type="checkbox" checked={selected.includes(i)} onChange={()=>toggle(i)}/>
       <span><b>{i+1} · {names[a.kind]}　{a.challenge?'挑战 · ':''}{a.skill}</b><span className="muted">{a.prompt}{a.track&&a.body?' '+a.body:''}{a.fields?.length?'　'+a.fields.map(f=>f.label).join(' / '):''}</span></span></label></li>)}</ol></>:<Loading/>}
    </details>
    {!limit&&<p className="warm">至少选一项内容。</p>}
    <label>给孩子的目标或留言 <small>（选填）</small>
     <input type="text" placeholder="比如，先自己试一试，再看提示" maxLength={32} value={note} onChange={e=>say(e.target.value)}/></label>
    <label className="check"><input type="checkbox" checked={repeat} onChange={e=>again(e.target.checked)}/>单独重练一次</label>
    <p className="muted">{repeat?'这次会另开一轮，已经做过的题也要再练。':'每日推荐、家长安排和自由选课中，同一天的相同题目只做一次。'}</p>
    <div className="buttons"><button className="primary" type="submit" disabled={busy||!plan||!limit}>
      <Plus size={20}/>{busy?'正在保存…':repeat?'确认重练':'加入'+(day===today?'今天':day===tomorrow?'明天':day.slice(5))+'的任务'}</button></div>
   </form>
   <TeacherSheet/>
 </div>
}


