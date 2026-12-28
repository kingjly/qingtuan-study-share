import {useState,useEffect,type ReactNode} from 'react'
import {CalendarDays,ChevronLeft,ChevronRight,RefreshCw,ArrowRight,Check,Lightbulb,ClipboardPlus,MicOff,BookOpen,ArrowUpRight} from 'lucide-react'
import {api} from './api'
import {type Subject,type Catalog,type Home,type Outcome,type Question,type Stage,type Art,stages,subkeys,subjects,offset,dateText,outcomes,go,message} from './model'
import {Loading,Alert,Back,Listen} from './ui'
import {SubjectPic,Diagram,Picture} from './Art'
import {TutorBrief,WorkTutor,type TutorSummary,type TutorTrace} from './TutorBrief'

type Counts=Record<Outcome|'done'|'completed'|'attempts'|'mistakes'|'supported'|'pending'|'checks'|'recovered'|'again'|'passes',number>
type Verdict='pass'|'again'
type Entry={id:string;skill:string;caption:string;lesson:string;stage:Stage;cycle:number;prompt:string;result:Outcome|null;attempts:number;level:number;at:string;mistake:boolean;solved:string|null;recovered:number;kind:string;verdict:Verdict|null}
type Point={id:string;skill:string;caption:string;lesson:string;counts:Counts;previous:Counts;records:Entry[]}
type SubjectReport={counts:Counts;previous:Counts;points:Point[];advice:string;lessons:{caption:string;completed:number;attempts:number;id:string}[]}
type Report={start:string;end:string;week:boolean;today:string;counts:Counts;previous:Counts;days:{day:string;counts:Counts}[];subjects:Record<Subject,SubjectReport>;tutor:TutorSummary}
const assistLabels:Record<string,string>={lookup:'随手查',handwriting:'笔迹转文字',transcribe:'录音转文字',dialogue:'AI 对话',local:'课内提示',speak:'云端朗读'}
type RecordDetail={
 assist?:Record<string,{at:string;count:number}>
 work:{id:string;caption:string;skill:string;subject:Subject;stage:Stage;cycle:number;lesson:string;version:string;opened:string;finished:string;result:Outcome|null;tries:number}
 question:Question&{hints?:string[];hintArt?:Art;resultArt?:Art}
 attempts:{num:number;answer:string;correct:number;at:string;help:number}[]
 guidance:{level:number;at:string;reason:string}[]
 checks:{verdict:Verdict;at:string}[]
 mistake:{opened:string;solved_by:string|null;solved:string|null}|null
 related:{id:string;prompt:string}[]
 similar:boolean;archived:boolean;tutor:TutorTrace[];tutorSource:{id:string;kind:string}|null
}
const V={pass:'读得不错',again:'再练一次'}
const stamp=(s:string)=>s.substring(0,16).replace('T',' ')
const md=(s:string)=>Number(s.slice(5,7))+'月'+Number(s.slice(8,10))+'日'
export function validDate(s:string){return /^20\d\d-\d\d-\d\d$/.test(s)&&!isNaN(Date.parse(s))&&offset(s,0)===s}
const live=(r:Counts)=>r.completed+r.attempts+r.checks+r.supported>0
const needs=(r:Entry)=>r.mistake||r.level>0||['corrected','helped','explained'].includes(r.result||'')||r.verdict==='again'
const countText=(r:Counts)=>[
 r.done?'答完 '+r.done+' 题':'',r.attempts&&!r.done?'作答 '+r.attempts+' 次':'',
 r.speak?'跟读 '+r.speak+' 项':'',r.open?'自查 '+r.open+' 项':'',r.checks?'抽查 '+r.checks+' 项':''
].filter(Boolean).join(' · ')||(r.supported?'看过提示':'暂无记录')
type ReportProps={day:string;catalog:Catalog;home:Home;route:string[]}
function Stats({c,full=false}:{c:Counts;full?:boolean}){
 const counts=full?
  [['完成题目',c.done],['作答次数',c.attempts],['独立答对',c.independent],['自己改对',c.corrected],['提示后对',c.helped],['看过讲解',c.explained],['新增错题',c.mistakes],['同类巩固',c.recovered]]:
  [['完成题目',c.done],['作答次数',c.attempts],['独立答对',c.independent],['新增错题',c.mistakes]]
 return <div className="stat-grid">{counts.map(([k,n])=><div key={k}><strong>{n}</strong><span>{k}</span></div>)}</div>
}
function Range({start,end,week,onChange,today,day}:{start:string;end:string;week:boolean;onChange:(s:string)=>void;today:string;day:string}){
 const len=week?7:1
 return <div className="period">
  <button className="line" aria-label={week?'上一周':'前一天'} disabled={start<='2000-01-01'} onClick={()=>onChange(offset(day,-len))}><ChevronLeft/></button>
  <label className="calendar">
    <CalendarDays size={18}/><b>{week?md(start)+' – '+md(end):dateText(day)}</b>
    <input aria-label="选择报告日期" type="date" min="2000-01-01" max={today} value={day} onChange={e=>{if(validDate(e.target.value)&&e.target.value<=today)onChange(e.target.value)}}/>
  </label>
  <button className="line" aria-label={week?'下一周':'后一天'} disabled={end>=today} onClick={()=>onChange(offset(day,len)>today?today:offset(day,len))}><ChevronRight/></button>
 </div>
}
function WeekChart({report:r,sub}:{report:Report;sub?:Subject}){
 const max=Math.max(1,...r.days.map(d=>d.counts.completed))
 return <div className="week-chart">
   <div className="between"><strong>每天完成了几项</strong><span className="muted">含跟读和自查</span></div>
   <div className="bars">{r.days.map(({day,counts},i)=>
    <a key={day} href={day<=r.today?'#parent/report/day/'+day+(sub?'/'+sub:''):undefined}
      title={md(day)+' · '+countText(counts)} aria-label={md(day)+' 完成 '+counts.completed+' 项'}>
      <b>{day<=r.today?counts.completed:'–'}</b>
      <i style={{height:Math.max(3,Math.round(57*counts.completed/max))}} className={counts.completed?'filled':''}/>
      <span>{'一二三四五六日'[i]}</span>
    </a>
   )}</div>
 </div>
}
function SubjectList({report:r,home,link,catalog}:{report:Report;home:Home;link:string;catalog:Catalog}){
 return <section className="report-subjects" aria-label="三科简报">{subkeys.map(s=>{
   const v=r.subjects[s],c=v.counts
   const courses=v.lessons
   const l=catalog.lessons.find(v=>v.id===home.positions[s])
   const plans=home.tasks.filter(t=>t.lesson[0]===s)
   const pending=plans.reduce((a,t)=>a+t.total-t.done,0)
   const hint=pending&&r.today===r.start?'今天还有 '+pending+' 项。':l?'课堂进度在 '+l.title+'。':'可先在课堂进度中选择课次。'
   return <a href={'#'+link+'/'+s} className={'subject-report parent-panel '+s} key={s}>
    <div><SubjectPic sub={s}/></div>
    <div className="report-brief">
      <div className="between"><h2>{subjects[s]}</h2><strong>{countText(c)}</strong></div>
      {!!courses.length&&<p>{courses[0].caption}{courses.length>1?' 等 '+courses.length+' 课':''}</p>}
      <div className="muted">{live(c)?v.advice:hint}</div>
    </div>
    <ChevronRight size={21}/>
   </a>
 })}</section>
}
function ShortPoint({point:p,week}:{point:Point;week:boolean}){
 const prev=p.previous,c=p.counts
 return <div className="point-notes">
   {c.done>0&&<span>独立 {c.independent} / {c.done} 题</span>}
   {c.attempts>0&&<span>作答 {c.attempts} 次</span>}
   {c.mistakes>0&&<span className="warm">新增错题 {c.mistakes}</span>}
   {c.recovered>0&&<span>已独立做对同类新题</span>}
   {live(prev)&&<span>{week?'上周':'前日'}{prev.done?'独立答对 '+prev.independent+' / '+prev.done+' 题':countText(prev)}</span>}
 </div>
}
function SubjectDetail({s,info,link,catalog,week,today}:{s:Subject;info:SubjectReport;link:string;catalog:Catalog;week:boolean;today:string}){
 const [show,set]=useState('all')
 const choose=(r:Entry)=>show==='all'||(show==='needs'?needs(r):r.kind==='speak')
 const points=info.points.filter(p=>p.records.some(choose))
 return <div className={'report-details '+s}>
  <div className="between"><h2>{subjects[s]} · 知识点</h2>
    <select aria-label="筛选记录" value={show} onChange={e=>set(e.target.value)}>
      <option value="all">全部记录</option><option value="needs">需要帮助</option><option value="speak">跟读与抽查</option>
    </select>
  </div>
  {!points.length&&<section className="parent-panel">
   <p>{show==='all'?'这段时间还没有这科的记录。':show==='needs'?'这段时间没有符合条件的求助或错题。':'这段时间没有跟读或抽查记录。'}</p>
   <button className="line" onClick={()=>go('parent/tasks/'+today+'/'+s)}>安排学习 <ArrowRight size={19}/></button>
  </section>}
  {points.map((p,i)=>{
   const name=catalog.lessons.find(l=>l.id===p.lesson)
   const records=p.records.filter(choose)
   return <section className="parent-panel skill-report" key={p.id}>
    <small>{name?catalog.books[name.book].name+' · ':''}{p.caption}</small>
    <h3>{p.skill}</h3>
    <ShortPoint point={p} week={week}/>
    <details open={i===0||show!=='all'}>
     <summary>查看 {records.length} 项记录</summary>
     {records.map(v=><a key={v.id} className="record-row" href={'#'+link+'/'+s+'/'+v.id}>
       <div>
        <div className="entry-caption"><span>{stamp(v.at).slice(5)} · {stages[v.stage]}{v.cycle?' · 重练':''}</span>
         <b className={needs(v)?'warm':''}>{v.result?outcomes[v.result]:v.kind==='speak'?'家长抽查':'还没做完'}</b></div>
        <p>{v.prompt}</p>
        <small>{v.kind==='speak'?(v.verdict?'已抽查 · '+V[v.verdict]:'可当面抽查'):v.kind==='open'?'查看自查标准':v.attempts+' 次作答'+(v.level?' · '+['','提示','示范','讲解'][v.level]:'')+(v.mistake?' · 新增错题':'')}</small>
       </div><ChevronRight size={20}/>
     </a>)}
    </details>
   </section>
  })}
 </div>
}

function Lines({q}:{q:RecordDetail['question']}){
 return <>
  {q.body&&<p className="passage">{q.body}</p>}
   {q.fields&&<ol>{q.fields.map((f,i)=><li key={i}>{f.label}　{f.options.length?f.options.join(' / '):'填数'}</li>)}</ol>}
   {q.model&&<p>家庭示例　{q.model}</p>}
  {q.art&&<div className="diagram"><Diagram spec={q.art}/></div>}
  {q.audio?.length>0&&<div className="record-audio">{q.audio.map((v,i)=>
    <div key={v.src+i}><div>{v.text} <small>{v.translation}</small></div><Listen compact clip={v} label="听示范"/></div>)}</div>}
  {q.options&&<div className="record-options">{q.options.map(o=><span key={o}>
   {q.pictures?.[o]&&<Picture name={q.pictures[o]}/>}{o}
       {q.voices?.[o]&&<Listen compact clip={{lang:'en',src:q.voices[o],text:o}} label="听"/>}</span>)}</div>}
 </>
}
function RecordView({id,back,today,catalog}:{id:string;back:string;today:string;catalog:Catalog}){
 const [r,set]=useState<RecordDetail>()
 const [pending,wait]=useState(false)
 const [notice,note]=useState('')
 const [err,fail]=useState('')
 const [assigned,added]=useState(false)
 const tomorrow=offset(today,1)
 function load(){
   fail('')
   return api<RecordDetail>('parent/record/'+encodeURIComponent(id)).then(set).catch(e=>fail(message(e)))
 }
 useEffect(()=>{void load()},[id])
 async function act(verdict?:Verdict){
  if(pending)return
  wait(true);fail('');note('')
  try{
   if(verdict){
     await api('parent/check',{work:id,verdict})
     await load()
     note('抽查已记录，今天可以修改。')
   }else{
     await api('parent/tasks',{day:tomorrow,similar:id})
     added(true)
     note('已放进 '+md(tomorrow)+' 的任务。')
   }
  }catch(e){fail(message(e))}
  finally{wait(false)}
 }
 const top=<Back to={back} label="回到知识点"/>
 if(!r)return <>{top}{err?<Alert retry={load} msg={err}/>:<Loading/>}</>
 const {question:q,work:w}=r
 const grade=r.checks[0]?.verdict
 const objective=q.kind!=='open'&&q.kind!=='speak'
 const lesson=catalog.lessons.find(l=>l.id===w.lesson)
 const timeline:{at:string;order:number;value:ReactNode}[]=[]
 for(const a of r.attempts){
    timeline.push({at:a.at,order:a.num*4,value:<div>
     <div className="entry-caption"><b className={a.correct?'':'warm'}>第 {a.num} 次 · {a.correct?'答对':'再试'}</b>
        <span>{['未看提示','看过提示','看过示范','看过讲解'][a.help]}</span></div>
     <p>{a.answer}{q.unit}</p>
    </div>})
 }
 for(const g of r.guidance){
   const level=g.level
   // Same-millisecond submissions remain in pedagogical order.
   const before=r.attempts.filter(a=>a.at<=g.at&&a.help<level).length
   timeline.push({at:g.at,order:before*4+level,value:<div className="help-step">
    <div className="entry-caption"><b>{['','提示','示范','完整讲解'][level]}</b>
      <span>{g.reason==='request'?'主动查看':g.reason==='legacy'?'旧版记录':'答错后出现'}</span></div>
    <p>{level===3?q.why:q.hints?.[level-1]}</p>
    {level===2&&q.hintSound&&<Listen clip={{lang:'zh',src:q.hintSound}} label="听示范"/>}
    {level===2&&q.hintArt&&<div className="diagram"><Diagram spec={q.hintArt}/></div>}
   </div>})
 }
 timeline.sort((a,b)=>a.at.localeCompare(b.at)||a.order-b.order)
 return <div className={'record-detail '+w.subject}>
   {top}
   {!!r.assist&&Object.keys(r.assist).length>0&&<details className="qt-record"><summary>这道题用过的工具</summary>
     {Object.entries(r.assist).map(([k,v])=><p key={k}>{assistLabels[k]} · {v.count} 次　最近 {stamp(v.at)}</p>)}
     <small>写字、说话和朗读只辅助输入与阅读，成绩以实际作答和解题提示为准。</small>
   </details>}
   <div className="between"><h1>学习记录</h1><span className="result-label">{w.result?outcomes[w.result]:'还没做完'}</span></div>
   <p className="muted">{lesson?catalog.books[lesson.book].name:subjects[w.subject]} · {w.caption} · {stages[w.stage]}{w.cycle?' · 家长重练':''}</p>
   {r.archived&&<p className="muted">这是保留的旧版题面。旧版图片或音频可能与当前资源不同。</p>}
   <section className="parent-panel">
    <span className="task-tag">{w.skill}</span>
    <h2>{q.prompt}</h2>
    <Lines q={q}/>
    {!objective&&<div className="record-check"><b>自查标准</b><p>{q.why}</p></div>}
    <div className="muted">进入于 {stamp(w.opened)}{w.finished&&' · 完成于 '+stamp(w.finished)}</div>
   </section>
   {objective&&<section className="parent-panel">
     <div className="between"><h2>作答过程</h2><span className="muted">共 {w.tries} 次作答</span></div>
     <p className="muted">这里保留本题从开始到现在的完整记录。</p>
     <ol className="history">{timeline.map((t,i)=><li key={i}><time>{stamp(t.at).slice(5)}</time>{t.value}</li>)}</ol>
     <div className="record-check"><b>参考答案　{q.answer}{q.unit}</b>
       {q.resultArt&&<div className="diagram"><Diagram spec={q.resultArt}/></div>}
       <p>{q.why}</p></div>
     {r.mistake&&<p className="muted">{stamp(r.mistake.opened)} 收进错题本</p>}
     {r.mistake?.solved_by&&<button className="line" onClick={()=>go(back+'/'+r.mistake?.solved_by)}>看后来做对的同类题 <ArrowUpRight size={19}/></button>}
     {r.related.map(v=><button key={v.id} className="line" onClick={()=>go(back+'/'+v.id)}>回顾原错题 · {v.prompt}<ArrowUpRight size={19}/></button>)}
   </section>}
   <WorkTutor items={r.tutor} source={r.tutorSource} work={id} canCreate={!!lesson&&!r.archived&&q.kind!=='speak'}/>
   {r.similar&&<section className="parent-panel">
    <h2>换一道题再试</h2>
    <p className="muted">保留这个知识点，换个题面。明天优先出现在孩子的首页。</p>
    <div className="buttons">
    {!assigned?<button className="primary" disabled={pending} onClick={()=>act()}><ClipboardPlus size={20}/>明天练一道同类题</button>:
      <button className="soft" onClick={()=>go('parent/tasks/'+tomorrow+'/'+w.subject)}>查看明天任务 <ArrowRight size={19}/></button>}
    </div>
   </section>}
   {q.kind==='speak'&&w.result==='speak'&&<section className="parent-panel">
     <h2>当面抽查</h2>
     <p className="muted"><MicOff size={16}/> 当面抽查无需录音。请孩子自己读一句，再记下听到的情况。</p>
     <div className="buttons">{(['pass','again'] as Verdict[]).map(k=>
       <button disabled={pending} className={grade===k?'primary':'soft'} aria-pressed={grade===k} key={k} onClick={()=>act(k)}>
        {grade===k&&<Check size={18}/>}{V[k]}
       </button>)}</div>
     {r.checks.map(c=><p className="muted" key={c.at}>{stamp(c.at)}　{V[c.verdict]}</p>)}
   </section>}
   {notice&&<div className="saved" role="status"><Check size={19}/>{notice}</div>}
   <Alert msg={err}/>
   <div className="between"><Back to={back} label="回到知识点"/><small className="muted">内容版本 {w.version}</small></div>
 </div>
}
export default function ParentReport({day:today,catalog,home,route}:ReportProps){
 const week=route[2]==='week'
 const day=validDate(route[3])&&route[3]<=today?route[3]:today
 const s=subkeys.find(v=>v===route[4])
 const id=route[5]
 const link='parent/report/'+(week?'week':'day')+'/'+day
 const [r,set]=useState<Report>()
 const [err,fail]=useState('')
 const [count,refresh]=useState(0)
 const [fetching,waiting]=useState(false)
 useEffect(()=>{
   if(id)return
   let current=true
   const load=()=>{
     if(document.hidden)return
     waiting(true)
     api<Report>('parent/report?day='+day+'&week='+week)
      .then(v=>{if(current){set(v);fail('')}})
      .catch(e=>{if(current)fail(message(e))}).finally(()=>{if(current)waiting(false)})
   }
   load()
   const i=setInterval(load,20000)
   document.addEventListener('visibilitychange',load)
   return ()=>{current=false;clearInterval(i);document.removeEventListener('visibilitychange',load)}
 },[day,week,count,id])
 if(s&&id)return <RecordView id={id} back={link+'/'+s} today={today} catalog={catalog} key={id}/>
 const toggle=(w:boolean,d:string)=>go('parent/report/'+(w?'week/':'day/')+d+(s?'/'+s:''))
 const renew=()=>refresh(v=>v+1)
 const info=s&&r?.subjects[s]
 const c=info?.counts||r?.counts
 const prev=info?.previous||r?.previous
 return <div className="report-page">
    <a className="train-link" href="#parent/skills">专项学习简报<span>掌握情况 · 建议抽查 →</span></a>
   {s&&<Back to={link} label="三科简报"/>}
   <div className="between">
    <h1>{s?subjects[s]:''}{week?'周报':s?'学习详情':day===today?'今日简报':'学习简报'}</h1>
    <div className="tabs" aria-label="报告周期">
     <button aria-pressed={!week} onClick={()=>toggle(false,day)}>按日</button>
     <button aria-pressed={week} onClick={()=>toggle(true,day)}>按周</button>
    </div>
   </div>
   <Alert msg={err} retry={renew}/>
   {r&&c&&prev?<><section className={'report-top parent-panel '+(s||'')}>
    <div className="between">
     <Range today={today} day={day} start={r.start} end={r.end} week={week} onChange={d=>toggle(week,d)}/>
     {today>r.end?<button className="line" onClick={()=>toggle(week,today)}>{week?'本周':'今天'}</button>:
      <button className="line" onClick={renew} disabled={fetching} aria-label="刷新报告"><RefreshCw size={18}/></button>}
    </div>
    <Stats c={c} full={!!s||week}/>
    <p className="muted">跟读 {c.speak} 项　自查 {c.open} 项　抽查 {c.checks} 项{c.again?'（需再练 '+c.again+' 项）':''}</p>
    {week&&!s&&<WeekChart report={r}/>}
    {week&&<p className="muted comparison">{live(prev)?'上周完成 '+prev.done+' 题，独立答对 '+prev.independent+' 题，新增错题 '+prev.mistakes+' 道。':'上周还没有记录，先看本周的具体练习。'}</p>}
   </section>
   <TutorBrief summary={r.tutor} subject={s} lesson={s?home.positions[s]:undefined} week={week} today={today}/>
   {info&&s?<SubjectDetail s={s} info={info} week={week} link={link} catalog={catalog} today={today}/>:
    <SubjectList report={r} catalog={catalog} home={home} link={link}/>}
   <details className="count-note"><summary>这些数字怎么算？</summary>
    <p>按北京时间，周一至周日为一周。每道客观题完成一次计一题，多次作答分别计数。只看提示不增加作答次数。完成时间和每次提交的时间分别统计。</p>
    <p>首次没有帮助就答对才算独立答对。自己改对、提示后答对和看过讲解分开列出。首次答错就收进错题本，同一题多次错只算一条。后续独立做对同类新题，原错题计入同类巩固。</p>
    <p>跟读、开放自查和家长抽查单列。同一项跟读每天保留最后一次抽查结果。历史简报按当时的结果统计，逐题详情可以看后来的练习。</p>
    <p>AI 辅导单列。待核对显示所选时段内提交、目前仍需处理的作业、订正请求和出题草稿。同一份作业的多道订正合并显示。再练按家长确认日期，订正按完成日期，讲解按请求日期分别统计。纸面订正和辅导建议不会增加独立答对次数。家长更正判定后，相关辅导条目会更新。</p>
   </details>
   </>:!err&&<Loading/>}
  </div>
}

