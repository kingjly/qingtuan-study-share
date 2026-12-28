import {ArrowUpRight,ChevronDown,ChevronRight,NotebookPen,ScanLine,Sparkles} from 'lucide-react'
import {subjects,type Subject} from './model'
import './tutor-brief.css'

type Source={id:string;kind:string;subject:Subject|'';title:string;day:string}
type Follow=Source&{index:number;num:string;focus:string;confirmed:string;corrected:string;alreadyFixed:boolean;due:string;attempts:number}
export type TutorSummary={
 pending:(Source&{state:string;requests?:number})[]
 follow:Follow[]
 helped:(Source&{level:number})[]
}
export type TutorTrace={id:string;kind:string;state:string;created:string;level:number;tip:string}
const names:Record<string,string>={photo:'纸上作业',paper:'试卷',judge:'开放题',generate:'组题草稿'}
const levels=['','第一步提示','分步提示','完整讲解']
const dayText=(v:string)=>Number(v.slice(5,7))+'月'+Number(v.slice(8,10))+'日'
const docLink=(id:string)=>'#parent/ai/doc/'+id
const label=(v:Source)=>v.subject?subjects[v.subject]+' · ':''

function FollowRow({item:r,today}:{item:Follow;today:string}){
 const marks=[
   r.confirmed&&dayText(r.confirmed)+' 确认再练',
   r.attempts>0&&'尝试订正 '+r.attempts+' 次',
   r.alreadyFixed&&(r.corrected?dayText(r.corrected)+' 已订正':'此前已订正'),
   r.due&&(r.due===today?'建议今天复习':'建议复习 '+dayText(r.due))
 ].filter(Boolean)
 return <div className="tb-follow">
   <a className="tb-row" href={docLink(r.id)}>
    <div><small>{label(r)}{r.focus||names[r.kind]} · 第 {r.num} 题</small>
     <b>{r.title}</b><small className="tb-marks">{marks.map((m,i)=><span key={i}>{m}</span>)}</small></div>
    <ChevronRight size={18}/>
   </a>
   <a className="tb-action" href={'#parent/ai/new/'+r.id+'/'+r.index}>出同类题<ArrowUpRight size={16}/></a>
 </div>
}

export function TutorBrief({summary,subject,lesson,week,today}:{summary:TutorSummary;subject?:Subject;lesson?:string;week:boolean;today:string}){
 const matches=(r:Source)=>!subject||subject===r.subject
 const pending=summary.pending.filter(matches)
 const follow=summary.follow.filter(matches)
 const helped=summary.helped.filter(matches)
 const fresh=follow.filter(r=>r.confirmed).length
 const fixed=follow.filter(r=>r.corrected).length
 const hasData=pending.length+follow.length+helped.length>0
 return <section className="tutor-brief" aria-label="辅导与订正">
  <div className="tb-links">
   <a href="#parent/ai"><Sparkles size={19}/>AI 辅导<ChevronRight size={16}/></a>
   <div>
    <a href="#parent/ai/photos"><ScanLine size={16}/>看作业</a>
    <a href={'#parent/ai/new'+(lesson?'/lesson/'+lesson:'')}><NotebookPen size={16}/>{lesson?'按进度出题':'智能出题'}</a>
   </div>
  </div>
  {hasData&&<details>
   <summary>
    <span className="tb-stats">
     {!!pending.length&&<span className="tb-attention">待核对 {pending.length} 份</span>}
     {!!fresh&&<span>再练 {fresh} 题</span>}
     {!!fixed&&<span>已订正 {fixed} 题</span>}
     {!fresh&&!fixed&&!!follow.length&&<span>复习跟进 {follow.length} 题</span>}
     {!!helped.length&&<span>提示与讲解 {helped.length} 次</span>}
    </span><ChevronDown size={18}/>
   </summary>
   {!!pending.length&&<><h3>{week?'这周':'这一天'}提交，仍需核对</h3>
    {pending.map(r=><a className="tb-row" key={r.id} href={docLink(r.id)}>
      <div><small>{dayText(r.day)} · {label(r)}{names[r.kind]}{r.state==='failed'?' · 需要重试':''}</small>
       {r.requests&&<small className="warm">孩子请你核对 {r.requests} 道订正</small>}<b>{r.title}</b></div>
      <ChevronRight size={18}/>
    </a>)}</>}
   {!!follow.length&&<><h3>再练与订正</h3>
    <small>复习日期供安排时参考，纸面订正单独记录。</small>
    {follow.map(r=><FollowRow item={r} today={today} key={r.id+'/'+r.num}/>)}</>}
   {!!helped.length&&<><h3>孩子请求的提示和讲解</h3>
    {helped.map(r=><a className="tb-row" key={r.id} href={docLink(r.id)}>
      <div><small>{dayText(r.day)} · {label(r)}{levels[r.level]}</small><b>{r.title}</b></div>
      <ChevronRight size={18}/>
    </a>)}</>}
  </details>}
 </section>
}

export function WorkTutor({items,source,work,canCreate}:{items:TutorTrace[];source:{id:string;kind:string}|null;work:string;canCreate:boolean}){
 if(!items.length&&!source&&!canCreate)return null
 return <section className="tutor-brief" aria-label="这道题的辅导">
  <div className="tb-links">
   <strong><Sparkles size={18}/>本题辅导</strong>
   {canCreate&&<a href={'#parent/ai/new/work/'+work}>围绕这道题出题<ArrowUpRight size={17}/></a>}
  </div>
  {source&&<a href={docLink(source.id)} className="tb-row">查看{source.kind==='paper'?'试卷练习':'组题'}来源<ChevronRight size={18}/></a>}
  {items.map(r=><a href={docLink(r.id)} key={r.id} className="tb-row">
   <div><small>{r.created.slice(0,16).replace('T',' ')} · {r.kind==='judge'?'开放题 · '+(r.state==='reviewed'?'已核对':'待核对'):levels[r.level]}</small>
    <p>{r.tip}</p></div><ChevronRight size={18}/>
  </a>)}
 </section>
}
