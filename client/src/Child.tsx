import {useEffect,useState} from 'react'
import {ChildTutor,MistakeCoach} from './Tutor'
import {BookMarked,Camera,Target,ArrowRight, ArrowUpRight, BadgeCheck, BookOpen, CalendarDays, Check, ChevronRight, ChevronDown, ClipboardList, Compass, Flag, Flower2, Footprints, Headphones, Heart, Leaf, Lightbulb, PencilLine, RefreshCcw, Search, Star, Trophy, Sailboat, ListChecks} from 'lucide-react'
import {subjects,subkeys,stagekeys,stages,group,title,go,dateText,message,outcomes,type Home,type Lesson,type Learn,type Subject,type Plan,type Catalog,type Mistake} from './model'
import { Empty,Listen,Loading,Alert,Meter,Back } from './ui'
import { Diagram,Mascot, SubjectPic } from './Art'
import { api } from './api'
export type ChildProps={home:Home;catalog:Catalog;learn:Learn}
const stageIcons={preview:BookOpen,review:RefreshCcw,practice:PencilLine,extend:Lightbulb}
const taskTag=(t:Plan)=>t.source==='parent'?(t.cycle?'家长重练':'家长布置'):t.source==='try'?'试一试':t.source==='due'||t.source==='weak'?'再练一次':t.source==='free'?'自由探索':stages[t.stage]
export function Today({home,catalog,learn}:ChildProps){
 const list=home.tasks
 const todo=list.filter(p=>p.done<p.total)
 const total=list.reduce((a,p)=>a+p.total,0)
 const done=list.reduce((a,p)=>a+p.done,0)
 const parent=todo.find(t=>t.source==='parent')
 const resume=parent?home.resume?.id===parent.id?home.resume:null:home.resume
 const next=parent||resume||todo[0]
 const active=next?.done>0||resume
 const name=next&&subjects[next.lesson[0] as Subject]
 const settled=!todo.length
 function start(){if(resume)learn({resume:true});else if(next)learn({task:next.id});else go('explore')}
 const headline=active?'接着学，继续出发！':settled?(list.length?'今天的任务完成啦！':'今天学点什么？'):'今天，来闯 '+todo.length+' 关！'
 return <div className="today">
  <section className="river">
   <img src="/river.svg" fetchPriority="high" alt="" className="river-art"/>
   <div className="river-text">
    <div className="date"><CalendarDays size={19}/>{dateText(home.day)}</div>
    <h1>{headline}</h1>
    {total>0&&<div className="hero-progress"><Meter done={done} total={total}/><span>{done} / {total} 项</span></div>}
    <div className="cta-row"><button className="primary start" onClick={start}>{active?'继续学习':next?'开始学习':'自由探索'} <ArrowRight size={24}/></button>
     {next&&<span className="next-label">{active?'接着学':'先学'}{name}</span>}</div>
    {resume&&['free','mix'].includes(resume.source)&&<div className="resume-label">{resume.caption}{resume.source==='free'?' · '+stages[resume.stage]:''}</div>}
   </div>
  </section>
  <a href="#tools" className="qt-launch"><span><BookMarked/></span><div><b>三科工具箱</b><small>查字词 · 玩数学 · 听英语</small></div><ChevronRight/></a>
  <div className="heading">
    <h2><Flag fill="#ffc462" stroke="#914c27" size={25}/>今日关卡</h2>
    <span>已完成 <b>{list.length-todo.length}</b> / {list.length} 关</span>
  </div>
  {!!list.length?<ol className="quests">{list.map((t)=>{
    const l=catalog.lessons.find(l=>l.id===t.lesson)!
    const full=t.done===t.total
    return <li key={t.id} className={'quest '+l.subject+(full?' complete':'')}>
     <button onClick={()=>learn({task:t.id})} aria-label={subjects[l.subject]+' '+l.title+' '+taskTag(t)+' '+t.done+'/'+t.total}>
      <div className="quest-top">
       <div><span className={'task-tag '+(t.source==='parent'?'important':'')}>{t.source==='parent'&&<ClipboardList size={15}/>}{taskTag(t)}</span>
         <h3>{subjects[l.subject]}</h3></div><SubjectPic sub={l.subject}/>
      </div>
      <div className="task-desc">{t.training?t.caption:l.topic}</div>
      <div className="quest-detail">{t.training?(t.ahead?'提前挑战':t.source==='due'?'独立再试一试':t.tutorOrigin?(t.note||'家长选的练习'):'专项训练'):<>{l.title}{!['auto','try'].includes(t.source)&&' · '+stages[t.stage]}</>}</div>
      {t.source==='parent'&&t.note&&<p className="note">{t.note}</p>}
      <div className="task-bottom"><div><b>{full?'已完成':t.done>0?'已完成 '+t.done+' / '+t.total+' 项':'共 '+t.total+' 项'}</b>
      <Meter done={t.done} total={t.total}/></div>
       <span className="arrow">{full?<Check/>:<ArrowRight/>}</span>
      </div>
     </button>
    </li>
  })}</ol>:<Empty title="从喜欢的一课开始吧" action="逛课程">选一本书，找一找你想学的内容。</Empty>}
  {Object.keys(home.upcoming).length>0&&<details className="preview-list">
   <summary><BookOpen size={18}/> 想提前看看下一课？<span>自选预习</span></summary>
   <div>{subkeys.map(s=>{
    const next=catalog.lessons.find(v=>v.id===home.upcoming[s])
    return next&&<button className={s} key={s} onClick={()=>learn({lesson:next.id,stage:'preview'})}>
     <b>{subjects[s]}</b>{next.title}<ChevronRight size={17}/></button>
   })}</div>
   <p className="muted">自选预习不算今天的关卡，学校进度不会变。</p>
  </details>}
  <a className="train-launch" href="#training"><span className="train-target"><Target size={29}/></span><span><b>专项训练</b><small>拼音、乘法、听力…选一项练一练</small></span><ChevronRight/></a>
  <a className="train-launch ai-entry" href="#coach"><span className="train-target"><Camera size={28}/></span><span><b>我的作业夹</b><small>{home.tutorCount?home.tutorCount+' 道题，来订正吧':'拍作业，和家长一起核对'}</small></span><ChevronRight/></a>
  <div className="today-foot">
    <a className="quick-review" href="#review/ca"><Sailboat size={22}/>期末复习 <ChevronRight size={18}/></a>
    <a href="#explore"><Compass size={21}/>自己选课 <ChevronRight size={18}/></a>
    {(home.pending+(home.tutorCount||0))>0&&<a href="#mistakes"><PencilLine size={20}/>{home.pending+(home.tutorCount||0)} 道题等你再试 <ChevronRight size={18}/></a>}
  </div>
 </div>
}

export function SubjectSwitch({value,choose,all=false}:{value:string;choose:(s:Subject|'all')=>void;all?:boolean}){
 return <div className="switch" role="group" aria-label="选择学科">{all&&<button aria-pressed={value==='all'} onClick={()=>choose('all')}>全部</button>}
 {subkeys.map(s=><button key={s} className={s} aria-pressed={s===value} onClick={()=>choose(s)}>{subjects[s]}</button>)}</div>
}

export function Explore({home,catalog,learn,route}:ChildProps&{route:string[]}){
 const initial=route[1]||'ca'
 const book=Object.hasOwn(catalog.books,initial)?catalog.books[initial]:catalog.books.ca
 const [search,setSearch]=useState('')
 const sub=book.subject
 const all=catalog.lessons.filter(l=>l.book===book.id)
 const current=home.positions[sub]
 const focus=all.find(l=>l.id===current)
 const [unit,setUnit]=useState(route[2]||focus?.unit||all[0]?.unit||'')
 useEffect(()=>{setUnit(route[2]||focus?.unit||all[0]?.unit||'');setSearch('')},[initial,route[2]])
 const needle=search.trim().toLowerCase()
 const units=group(all,l=>l.unit)
 const visible=needle?all.filter(l=>[l.title,l.unit,l.goal,l.topic].join(' ').toLowerCase().includes(needle)):units[unit]||[]
 function selectUnit(u:string){
   setUnit(u)
   setSearch('')
   history.replaceState(null,'','#explore/'+book.id+'/'+encodeURIComponent(u))
 }
 return <div className="explore">
  <div className="heading page-title"><h1>自由探索</h1><span><BookOpen size={18}/>{book.edition}</span></div>
  <a href={'#tools/'+sub} className="qt-launch"><span><BookMarked/></span><div><b>三科工具箱</b><small>{sub==='c'?'查拼音、多音字和笔顺':sub==='m'?'玩点阵、看乘除关系':'查单词、听一听'}</small></div><ChevronRight/></a>
  <div className="catalog-toolbar">
   <SubjectSwitch value={sub} choose={s=>{if(s!=='all')go('explore/'+(home.positions[s]?.slice(0,2)||s+initial[1]))}}/>
   <div className="switch book-switch" role="group" aria-label="选择册次">
    {['a','b'].map((k,i)=><button key={k} aria-pressed={book.id===sub+k} onClick={()=>go('explore/'+sub+k)}>{i?'下册':'上册'}</button>)}
   </div>
   <a className="line quick-training" href={'#training/'+sub}><Target size={20}/>专项训练</a>
   <a className="line quick-review" href={'#review/'+book.id}><Sailboat size={20}/>期末复习</a>
   <label className="find"><Search size={19}/><input aria-label="搜课名" type="search" placeholder="搜课名" value={search} onChange={e=>setSearch(e.target.value)}/></label>
  </div>
  {!all.length?<Empty title="这册还没有课程" action="" >换一本书看看吧。</Empty>:<div className="book-grid">
   <nav className="units" aria-label="按单元选择">
    {Object.keys(units).map((u,i)=><button key={u} aria-current={!needle&&unit===u?'true':undefined} onClick={()=>selectUnit(u)}>
     <span className="unit-index">{String(i+1).padStart(2,'0')}</span><span>{u}</span>{u===focus?.unit&&<Flag size={17}/>}</button>)}
   </nav>
   <div className="course-sheet">
    {needle?<div className="search-results">
      <b aria-live="polite">找到 {visible.length} 项</b><button className="soft" onClick={()=>setSearch('')}>清空搜索</button>
    </div>:<>
     <label className="compact-units"><span>选单元</span><span className="unit-value" aria-hidden="true">{unit}<ChevronDown size={19}/></span>
      <select aria-label="选单元" value={unit} onChange={e=>selectUnit(e.target.value)}>
      {Object.keys(units).map(u=><option key={u}>{u}</option>)}</select></label>
     <div className="heading"><h2>{unit}</h2><span>{visible.length} 项</span></div>
    </>}
    {!visible.length&&<div className="empty"><p>没有找到这一课，换个词试试。</p></div>}
    {visible.map(l=><a key={l.id} className={'lesson-link '+l.subject} href={'#lesson/'+l.id}>
      <div><strong>{l.title} {l.id===current&&<small className="little-tag">课堂进度</small>}</strong>
       <span>{l.topic}</span></div>
      {stagekeys.some(k=>!!home.progress[l.id+'/'+k])&&<span className="learned"><Check size={17}/>今天学过</span>}
      <ChevronRight size={22}/></a>)}
    {focus&&focus.unit!==unit&&<button className="line" onClick={()=>selectUnit(focus.unit)}><Flag size={17}/> 回到课堂进度</button>}
   </div>
  </div>}
 </div>
}

export function LessonView({home,catalog,learn,lesson:l}:ChildProps&{lesson:Lesson}){
 return <div className={'narrow '+l.subject}><Back to={'explore/'+l.book+'/'+encodeURIComponent(l.unit)} label="回到课程"/>
   <section className="course-head">
    <div><strong>{catalog.books[l.book].name} · {l.unit}</strong><h1>{l.title}</h1><p>{l.goal}</p></div>
    <SubjectPic sub={l.subject}/>
   </section>
   <div className="path">
   {stagekeys.map((k,i)=>{
    const Icon=stageIcons[k]
    const count=l.stages[k]||0
    const done=home.progress[l.id+'/'+k]||0
    return count>0&&<button key={k} onClick={()=>learn({lesson:l.id,stage:k})}>
     <span className={'icon-tile step'+i}><Icon size={26}/></span>
     <span><b>{stages[k]}</b><small>{['先认识今天的新朋友','回想课堂上学过的内容','换个问题，自己试试','动手做一做，开口讲一讲'][i]}</small></span>
     <strong>{done===count?'完成啦':done>0?done+' / '+count:count+' 项'}</strong>
     {done===count?<BadgeCheck/>:<ChevronRight/>}
    </button>
   })}
   </div>
   <div className="lesson-extra">
    <a href={'#review/'+l.book+'/'+l.code.slice(0,4)+'/deep/5'}><Star size={20}/>本单元挑战</a>
    {l.subject==='c'&&<a href={'#words/'+l.book+'/'+l.code.slice(0,4)+'/'+l.code}><PencilLine size={20}/>认字、写字和听写</a>}
   </div>
   <p className="small-center">自己选课不会改变学校进度。</p>
 </div>
}

export function Mistakes({learn,home}:ChildProps){
 const [data,set]=useState<Mistake[]>()
 const [err,error]=useState('')
 const [sub,subject]=useState<Subject|'all'>('all')
 const [showAll,filter]=useState(false)
 const [extra,total]=useState<number>()
 function fetchList(){error('');api<Mistake[]>('mistakes').then(set).catch(e=>error(message(e)))}
 useEffect(fetchList,[home.pending,home.stats.done,home.stats.recovered,home.day])
 const list=(data||[]).filter(r=>(showAll||!r.solved)&&(sub==='all'||r.subject===sub))
 return <div className="narrow">
  <div className="heading page-title"><h1>错题本</h1><span>还有 {home.pending+(home.tutorCount||0)} 道要巩固</span></div>
  <a href={'#tools/'+sub} className="qt-launch"><span><BookMarked/></span><div><b>三科工具箱</b><small>{sub==='c'?'查拼音、多音字和笔顺':sub==='m'?'玩点阵、看乘除关系':'查单词、听一听'}</small></div><ChevronRight/></a>
  <div className="catalog-toolbar">
   <SubjectSwitch value={sub} choose={subject} all/>
   <label className="check"><input type="checkbox" checked={showAll} onChange={e=>filter(e.target.checked)}/>也看已巩固</label>
  </div>
  <ChildTutor compact learn={learn} subject={sub} showAll={showAll} report={total}/>
  {err?<Alert msg={err} retry={fetchList}/>:!data?<Loading/>:!list.length?extra!==0?null:<Empty title="这儿还没有错题">遇到难题不用怕，可以换一道再试。</Empty>:
   list.map(r=><section className={'mistake-box '+r.subject} key={r.id}>
    <div className="muted">{subjects[r.subject]} · {r.caption} · {r.day.slice(5)}</div>
    <h2>{r.skill}</h2>
    <p>{r.prompt}</p>
    {r.body&&<p>{r.body}</p>}
    {r.audio.map(a=><Listen key={a.src} clip={a} compact/>)}
    {r.why&&<details><summary>回顾原题 · {r.result&&outcomes[r.result]}</summary>
    {r.art&&<Diagram spec={r.art}/>}<p>{r.why}</p></details>}
    <MistakeCoach item={r} enabled={!!home.tutor} epoch={home.epoch}/>
    <div className="between"><span>{r.solved?'已独立做对同类题':r.why?'再试试同类题':'原题还没有做完'}</span>
     {!r.result&&r.original&&<button className="soft" onClick={()=>learn({original:r.id})}>接着做原题 <ArrowRight size={18}/></button>}
    {r.available&&<button className="soft" onClick={()=>learn({mistake:r.id})}>换题再试 <ArrowRight size={18}/></button>}
    </div>
   </section>)}
 </div>
}
export function Collection({home}:{home:Home}){
 const s=home.stats
 const all=[
  [Leaf,'第一片叶子',s.done,1,'完成学习小任务'],[Flower2,'三色花园',s.subjects,3,'学习不同科目'],[Headphones,'声音收藏家',s.spoken,3,'完成跟读'],
  [Heart,'勇敢再试',s.recovered,1,'独立做对错题的同类题'],[PencilLine,'巧手小匠',s.hands,3,'完成动手和表达活动'],[Footprints,'水巷旅行家',s.days,7,'在不同的日子学习'],
  [Star,'闪亮小星星',s.done,30,'完成学习小任务'],[Trophy,'青团好伙伴',s.done,100,'完成学习小任务']
 ] as const
 return <div><div className="heading page-title"><h1>我的收集册</h1><span>收集到 {all.filter(([, ,num,total])=>num>=total).length} / {all.length} 枚</span></div>
 <div className="stamp-grid">{all.map(([Icon,label,count,target,desc],i)=>
  <div key={label} className={'stamp step'+(i%4)+(count>=target?' won':'')}>
  <span><Icon size={44} strokeWidth={2.1}/></span>
  <h2>{label}</h2><p>{desc}</p><b>{count>=target?'已收集':count+' / '+target}</b></div>)}</div></div>
}

export function Review({home,catalog,learn,route}:ChildProps&{route:string[]}){
 const book=catalog.books[subkeys.flatMap(s=>[s+'a',s+'b']).find(b=>b===route[1])||'ca']
 const lessons=catalog.lessons.filter(l=>l.book===book.id)
 const sub=book.subject
 const units=group(lessons,l=>l.code.slice(0,4))
 const school=catalog.lessons.find(l=>l.id===home.positions[sub])
 const learned=school?lessons.filter(l=>l.id<=school.id):[]
 const canLimit=!!learned.length&&!home.conflicts.includes(book.id)
 const initial=Object.hasOwn(units,route[2])?route[2]:''
 const [scope,setScope]=useState(initial?'unit':route[2]==='book'?'book':canLimit&&(route[2]==='class'||learned.length<lessons.length)?'class':'book')
 const [unit,chooseUnit]=useState(initial||learned.at(-1)?.code.slice(0,4)||Object.keys(units)[0])
 const actual=scope==='class'&&!canLimit?'book':scope
 const range=actual==='book'?lessons:actual==='class'?learned:units[unit]
 const [mode,setMode]=useState(['base','deep'].includes(route[3])?route[3]:'mix')
 const [limit,setLimit]=useState([10,15].includes(Number(route[4]))?Number(route[4]):5)
 const total=range.reduce((n,l)=>n+l.reviewCount,0)
 const deep=range.reduce((n,l)=>n+l.deepCount,0)
 const count=(x:number,d:number)=>mode==='deep'?d:mode==='base'?x-d:x
 const size=count(total,deep)
 const seen=range.reduce((n,l)=>n+count(home.reviewed[l.id]||0,home.deepReviewed[l.id]||0),0)
 const covered=range.reduce((n,l)=>n+(home.coverage[l.id]||0),0)
 const remain=Math.min(limit,size-seen)
 const id=actual==='unit'?unit:actual
 useEffect(()=>{history.replaceState(null,'','#review/'+book.id+'/'+id+'/'+mode+'/'+limit)},[book.id,id,mode,limit])
 const resume=home.resume?.source==='mix'&&!home.resume.series&&home.resume.book===book.id&&home.resume.scope===id&&home.resume.mode===mode&&home.resume.limit===limit?home.resume:null
 const number=resume?resume.total-resume.done:remain
 const label=actual==='class'?'学到《'+range.at(-1)!.title+'》':actual==='unit'?range[0].unit:'整册一起练'
 const parent=home.tasks.find(t=>t.source==='parent'&&t.done<t.total)
 return <div className={'revision '+sub}>
  <div className="heading page-title"><h1>期末复习</h1><a className="back" href={'#explore/'+book.id}><BookOpen size={20}/>回到选课</a></div>
  <a href={'#tools/'+sub} className="qt-launch"><span><BookMarked/></span><div><b>三科工具箱</b><small>{sub==='c'?'查拼音、多音字和笔顺':sub==='m'?'玩点阵、看乘除关系':'查单词、听一听'}</small></div><ChevronRight/></a>
  <div className="catalog-toolbar">
    <SubjectSwitch value={sub} choose={s=>{if(s!=='all')go('review/'+s+book.id[1])}}/>
    <div className="switch book-switch" role="group" aria-label="选择册次">
     {['a','b'].map((k,i)=><button key={k} aria-pressed={book.id===sub+k} onClick={()=>go('review/'+sub+k)}>{i?'下册':'上册'}</button>)}
    </div>
  </div>
  {parent&&<a className="priority" href="#today"><ClipboardList size={21}/>还有家长布置的任务，先回去看看 <ChevronRight size={19}/></a>}
  {catalog.rounds[book.id]&&<a className="term-entry" href={'#autumn/'+book.id+'/'+id}>
    <span className="term-icon"><Trophy size={24}/></span><div><b>上册专项与期末闯关</b>
    <small>{sub==='c'?'部首查字、选词填空、阅读找依据':sub==='m'?'看图列式、推算验算、动手讲数学':'听音排图、听懂两条线索、家庭对话'}</small></div><ChevronRight/>
  </a>}
  <section className="revision-board">
    <div className="revision-options">
      <h2>{book.name} · 想复习哪里？</h2>
      <div className="review-choices" role="group" aria-label="复习范围">
        {canLimit&&<button onClick={()=>setScope('class')} aria-pressed={actual==='class'}><Flag/>跟着课堂</button>}
        <button onClick={()=>setScope('book')} aria-pressed={actual==='book'}><BookOpen/>整册</button>
        <button onClick={()=>setScope('unit')} aria-pressed={actual==='unit'}><ListChecks/>选单元</button>
      </div>
      {actual==='unit'?<label>选一组内容
        <select value={unit} onChange={e=>chooseUnit(e.target.value)}>
         {Object.entries(units).map(([k,list])=><option key={k} value={k}>{list[0].unit}</option>)}
        </select>
      </label>:<p className="scope-name">{label}</p>}
      {school&&range.some(l=>l.id>school.id)&&<p className="notice-range">这里有还没学到的课。自己选着练，学校进度不会变。</p>}
      <div className="review-set" role="group" aria-label="难度">
        {['mix','base','deep'].map((m,i)=><button key={m} aria-pressed={mode===m} onClick={()=>setMode(m)}>{['综合','基础','挑战'][i]}</button>)}
      </div>
      <p className="mode-intro">{mode==='base'?'先把课内知识练熟。':mode==='mix'?'基础和挑战穿插，优先练家长选的题。':sub==='c'?'试试字词辨析、阅读推理和句子排序。':sub==='m'?'读懂条件，多想一步，自己算出答案。':'听清多条线索，试试排图、选答语和连词成句。'}</p>
      <div className="review-set" role="group" aria-label="每组题量">
        {[5,10,15].map(n=><button key={n} aria-pressed={limit===n} onClick={()=>setLimit(n)}>{n} 题</button>)}
      </div>
      <p className="muted">今天已练 {seen} / {size} 题{remain<limit&&remain>0?'，剩下的一组做完。':''}</p>
    </div>
    <div className="revision-start">
      <div className="lake">
        <div className="lake-sky"><Star size={22} fill="#ffd783"/><Mascot size={88} happy/><Star size={29} fill="#ffd783"/></div>
        <svg viewBox="0 0 340 68" aria-hidden="true"><path d="M3 54 Q34 42 64 54T126 54M228 44q19-8 34 0t33 0M177 59q13-6 25 0t25 0" fill="none" stroke="#6bbaac" strokeLinecap="round" strokeWidth={4}/>
         <g stroke="#5c4931" strokeWidth={3.6} strokeLinejoin="round"><path d="M69 8h202l-32 29q-6 5-13 5H113q-8 0-13-5Z" fill="#ffbf65"/><path d="M70 8l100 21L271 8l-101 0Z" fill="#ffdec1"/><path d="m99 36 71-7 70 7" fill="none" strokeWidth={2.5}/></g>
         <path d="m300 21-19-4q24-17 45 1-11 17-43 9Z" fill="#77bc7a"/></svg>
      </div>
      <h2>{remain?(resume?'还剩 ':'这次练 ')+number+' 题':'这里今天练完啦！'}</h2>
      <p>{remain?(resume?'上回做到的地方还记着。':'今天做完的题会跳过。'):'喝口水，休息一下吧。'}</p>
      {remain>0?<button className="primary" onClick={()=>learn(resume?{resume:true}:{mix:book.id,scope:id,mode,limit})}>{resume?'接着练':'开始复习'}<ArrowRight/></button>:<a className="soft" href="#today">回到今天</a>}
      {remain>0&&<button className="line qt-quiz-start" onClick={()=>learn({mix:book.id,scope:id,mode,limit,quiz:true})}><ListChecks/>{home.assist?.mode==='quiz'?'继续独立小测':'独立小测 · 交卷再看答案'}</button>}
    </div>
    {sub==='c'&&<div className="unit-extras"><a className="word-link" href={'#words/'+book.id+'/'+id}><PencilLine/><span><b>认字、写字和听写</b><small>分清本课哪些要读，哪些要写。也能练老师听写单。</small></span><ChevronRight/></a>
      <a className="word-link paper-link" href={'#paper/'+book.id+'/'+(range.filter(l=>!l.code.startsWith(book.id+'09')).at(-1)?.code.slice(0,4)||book.id+'01')}><BookOpen/><span><b>单元纸笔练习</b><small>补字、写句子、读短文。可打印，有家长核对页。</small></span><ChevronRight/></a>
    </div>}
  </section>
  <details className="review-map"><summary>复习范围 · 共 {total} 题，含 {deep} 道挑战</summary>
    <p>累计做过 {covered} / {total} 道不同的题。做过包括看过讲解，掌握情况请看家长分析。字词自查单独记录。</p>
    {range.map(l=><a key={l.id} href={'#lesson/'+l.id}><span>{l.title}</span><small>做过 {home.coverage[l.id]||0} / {l.reviewCount} 题{l.deepCount?' · 含挑战 '+l.deepCount+' 题':''}</small></a>)}
  </details>
 </div>
}

