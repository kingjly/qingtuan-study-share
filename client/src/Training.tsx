import {useEffect,useState} from 'react'
import {ArrowRight, ArrowLeft, Volume2, PenLine, MessageCircle, BookOpenText, WholeWord, Calculator, Puzzle, Shapes, ShoppingBag, AudioLines, Mic, Speech, BookMarked, Divide, ChevronRight, Target, RotateCw, Check, Pin, ListChecks, CalendarDays, Sprout, RefreshCw, Search, CircleCheck, Flag, Plus, type LucideIcon} from 'lucide-react'
import {api} from './api'
import {type Subject,type Catalog,type Topic,type Gate,type Learn,type Drill,type Home,subjects,subkeys,go,message,offset} from './model'
import {Alert,Loading} from './ui'
import {Mascot} from './Art'

const symbols:Record<string,[LucideIcon,string]>={
 sound:[Volume2,'ā á ǎ à'],chars:[WholeWord,'晴 · 情'],write:[PenLine,'听一听'],phrase:[MessageCircle,'说句话'],read:[BookOpenText,'找线索'],
 times:[Calculator,'6 × 7'],divide:[Divide,'24 ÷ 6'],calc:[Shapes,'38 + 7'],story:[ShoppingBag,'算一算'],logic:[Puzzle,'找规律'],
 listen:[AudioLines,'Listen'],vocab:[BookMarked,'Apple'],say:[Mic,'Speak'],dialog:[Speech,'Hello!']
}
const routeFor=(parent:boolean)=>parent?'parent/training':'training'
type SetupProps={home:Home;catalog:Catalog;route:string[];learn?:Learn}
type Choice={id:string;label:string;lane:string;prompt:string;body:string;lesson:string;book:string;deep:boolean;face:string}
type Preview={planned:number;limit:number;available:number;total:number;sample:Choice[];choices:Choice[];offset:number;day:string;resume?:boolean}
const modes=[['mix','综合'],['base','基础'],['deep','挑战']]
const firstLane:Record<string,string>={times:'口诀求积',divide:'口诀求商',sound:'声调',write:'词语听写',listen:'听词选图',say:'单词跟读',chars:'看字认读'}
function Gallery({home,catalog,route,learn}:SetupProps){
 const parent=!learn
 const sub=subkeys.find(s=>s===route[1])||'c'
 const base=routeFor(parent)
 const [levels,setLevels]=useState<Record<string,{done:number;strong:number;due:number}>>({})
 useEffect(()=>{let live=true;api<typeof levels>('training').then(v=>{if(live)setLevels(v)}).catch(()=>{});return ()=>{live=false}},[home.day])
 const day=route[3]||home.day
 return <section className={'train '+sub}>
    <a className="train-back" href={parent?'#parent/tasks/'+day:'#today'}><ArrowLeft size={18}/>{parent?'安排任务':'回到今天'}</a>
    <div className="train-hero">
      <div><small><Target size={17}/>{parent?'跨课布置':'今天练什么'}</small>
       <h1>{parent?'布置专项训练':'专项训练'}</h1>
       <p>{parent?'选出想加强的本领，系统会帮你配题。':'和青团一起练本领！'}</p></div>
      <div className="train-art"><span className="flag"><Flag size={30} fill="currentColor"/></span><Mascot size={108} happy/></div>
    </div>
    <nav aria-label="专项学科" className="train-tabs">{subkeys.map(s=>
      <a key={s} className={s} href={'#'+base+'/'+s+(parent?'//'+day:'')} aria-current={s===sub?'page':undefined}>{subjects[s]}</a>)}</nav>
    <div className="train-grid">{catalog.training.filter(t=>t.subject===sub).map(t=>{
     const [Icon,example]=symbols[t.id]
     return <a key={t.id} className="train-tile" href={'#'+base+'/'+sub+'/'+t.id+(parent?'/'+day:'')}>
       <div className="tile-art"><Icon size={28}/><span>{example}</span></div>
       <div><h2>{t.name}<ChevronRight size={22}/></h2><p>{t.desc}</p>
       {levels[t.id]&&<small className="train-level"><Sprout size={16}/>练过 {levels[t.id].done} 项 · {levels[t.id].due?'待复测 '+levels[t.id].due+' 项':'稳定 '+levels[t.id].strong+' 项'}</small>}</div></a>
    })}</div>
    {parent&&<a className="train-link" href="#parent/skills">专项学习简报<span>抽查和复测 →</span></a>}
 </section>
}

export function Training(props:SetupProps){
 const topic=props.catalog.training.find(t=>t.id===props.route[2])
 return topic?<Setup {...props} topic={topic}/>:<Gallery {...props}/>
}

function Setup({home,catalog,learn,route,topic:t}:SetupProps&{topic:Topic}){
 const parent=!learn,sub=t.subject
 const [day,setDay]=useState(/^\d{4}-\d{2}-\d{2}$/.test(route[3]||'')?route[3]:home.day)
 const [cfg,change]=useState<Drill>({topic:t.id,lane:t.lanes.includes(route[4])?route[4]:firstLane[t.id]||'',mode:'mix',book:'',unit:'',tables:[],amount:5,search:route[5]||'',ahead:false})
 const [pins,pin]=useState<Choice[]>([]),[skip,omit]=useState<string[]>([])
 const [off,page]=useState(0),[preview,show]=useState<Preview>()
 const [repeat,again]=useState(false),[note,say]=useState('')
 const [error,fail]=useState(''),[busy,wait]=useState(false),[saved,notice]=useState('')
 const [more,details]=useState(false),[changing,chooseSwap]=useState<Choice>()
 const [rev,refresh]=useState(0)
 const subjectLesson=catalog.lessons.find(l=>l.id===home.positions[sub])
 const units=Array.from(new Map(catalog.lessons.filter(l=>l.subject===sub&&(!cfg.book||cfg.book===l.book))
     .map(l=>[l.code.slice(0,4),(l.book[1]==='a'?'上 · ':'下 · ')+l.unit])).entries())
 const teacher=cfg.lane==='老师听写单'
 const multi=['times','divide'].includes(t.id)&&['口诀求积','补因数','口诀求商','看图与列式'].includes(cfg.lane)
 const custom={...cfg,pins:pins.map(c=>c.id),skip,day,note,repeat}
 const valid=!!day&&day>=home.day&&day<=offset(home.day,30)
 function update(part:Partial<Drill>){
    change({...cfg,...part});pin([]);omit([]);page(0);chooseSwap(undefined);notice('');show(undefined)
 }
 useEffect(()=>{
    let active=true
    show(undefined);fail('')
    const timer=window.setTimeout(()=>{
      api<Preview>(parent?'parent/training/preview?offset='+off:'training/preview',parent?custom:cfg).then(v=>{if(active)show(v)}).catch(e=>{if(active)fail(message(e))})
    },120)
    return ()=>{active=false;clearTimeout(timer)}
 },[cfg,off,pins,skip,day,repeat,rev,home.day,home.positions[sub]])
 function select(v:Choice){
    if(!preview)return
    const chosen=pins.some(x=>x.face===v.face)
    if(changing){
        if(preview.sample.some(x=>x.face===v.face))return
        const others=pins.filter(x=>x.face!==changing.face)
        omit([...skip.filter(k=>k!==v.id),changing.id])
        pin([...others,v]);chooseSwap(undefined)
    }else if(chosen)pin(pins.filter(x=>x.face!==v.face))
    else if(pins.length<cfg.amount)pin([...pins,v])
    notice('')
 }
 async function assign(){
    wait(true);fail('')
    try{
       const r=await api<{total:number}>('parent/training',custom)
       notice(day+' 已安排 '+r.total+' 项'+(r.total<cfg.amount?'，按实际可用题量布置。':'。'))
    }catch(e){fail(message(e))}finally{wait(false)}
 }
 const [Icon]=symbols[t.id]
 const count=preview?.total||0
 const back='#'+routeFor(parent)+'/'+sub+(parent?'//'+day:'')
 const button=parent?'加入家长任务':preview?.resume?'继续这一组':cfg.ahead?'开始提前挑战':'开始练习'
 return <div className={'train train-setup '+sub}>
    <div className="between"><a className="train-back" href={back}><ArrowLeft size={18}/>换个专项</a>
    <span className="train-caption">{subjects[sub]} · {parent?'家长布置':cfg.ahead?'自选挑战':'跟着课堂'}</span></div>
    <div className="train-title"><span><Icon/></span><div><h1>{t.name}专项</h1><p>{t.desc}</p></div></div>
    <div className="train-config">
     <section>
       <h2>选个小目标</h2>
       <div className="train-pills">{['',...t.lanes].map(l=>
        <button key={l} aria-pressed={cfg.lane===l} onClick={()=>update({lane:l,tables:[],search:'',...(l==='老师听写单'?{ahead:false,unit:'',mode:'mix'}:{})})}>{l||'综合练习'}</button>)}</div>
       {multi&&<><h3>哪几句口诀？<small>可多选</small></h3><div className="train-pills nums">
         {[0,1,2,3,4,5,6,7,8,9].map(n=><button key={n} aria-pressed={n?cfg.tables.includes(n):!cfg.tables.length}
          onClick={()=>update({tables:!n?[]:cfg.tables.includes(n)?cfg.tables.filter(x=>x!==n):[...cfg.tables,n].sort()})}>{n||'全部'}</button>)}</div></>}
     </section>
     <section>
       <h2>练多少</h2>
       <div className="train-twins">
        <div className="train-pills">{[5,10,15].map(n=><button key={n} aria-pressed={cfg.amount===n} onClick={()=>update({amount:n})}>{n} 道</button>)}</div>
        {!teacher&&<div className="train-pills">{modes.map(([id,label])=><button key={id} aria-pressed={cfg.mode===id} onClick={()=>update({mode:id})}>{label}</button>)}</div>}
       </div>
       {parent&&<label className="train-amount">自定题量<select value={cfg.amount} onChange={e=>update({amount:Number(e.target.value)})}>{Array.from({length:15},(_,i)=><option key={i} value={i+1}>{i+1} 项</option>)}</select></label>}
     </section>
     <section>
       <h2>练习范围</h2>
       {!teacher&&<div className="train-pills"><button aria-pressed={!cfg.ahead} onClick={()=>update({ahead:false})}>跟着课堂</button>
         <button aria-pressed={cfg.ahead} onClick={()=>update({ahead:true})}>提前挑战</button></div>}
       <p className={'train-tip '+(cfg.ahead?'gold':'')}>{teacher?'按家长的听写单选词。没有示范音时请家长报读。':cfg.ahead?'可以练还没学过的内容。单独记录，不改变课堂进度。':
         subjectLesson?'已学到 '+catalog.books[subjectLesson.book].name+' · '+subjectLesson.title:'还没设置这门课的进度。可以先选提前挑战，或请家长设置课堂进度。'}</p>
       {!teacher&&!subjectLesson&&!cfg.ahead&&<button className="soft" onClick={()=>update({ahead:true,amount:5})}>先体验 5 项</button>}
       <div className="train-fields"><label>教材<select value={cfg.book} onChange={e=>update({book:e.target.value,unit:''})}>
         <option value="">上下册</option><option value={sub+'a'}>二年级上册</option><option value={sub+'b'}>二年级下册</option></select></label>
        {!teacher&&<label>单元<select value={cfg.unit} onChange={e=>update({unit:e.target.value})}><option value="">全部单元</option>
          {units.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select></label>}
        <label>找一找<input maxLength={50} type="search" value={cfg.search} onChange={e=>update({search:e.target.value})} placeholder={sub==='c'?'输入字、词或课名':sub==='m'?'题目关键词':'输入单词或课名'}/></label>
       </div>
       {home.conflicts.some(v=>v[0]===sub&&(!cfg.book||v===cfg.book))&&<p className="train-tip gold">有教材与课本不一致，已暂停对应的自动推荐。</p>}
       {parent&&<a className="train-back" href="#parent/progress">调整课堂进度 <ChevronRight size={17}/></a>}
     </section>
     {parent&&<section>
       <h2><CalendarDays size={21}/> 布置给孩子</h2>
       <div className="train-fields">
         <label>日期<input type="date" min={home.day} max={offset(home.day,30)} value={day} onChange={e=>{setDay(e.target.value);notice('')}}/></label>
         <label>给孩子留言<input value={note} maxLength={32} placeholder="选填" onChange={e=>say(e.target.value)}/></label>
       </div>
       <label className="check"><input type="checkbox" checked={repeat} onChange={e=>{again(e.target.checked);notice('')}}/>单独重练一次，不合并今天的练习</label>
       <button className="line train-preview" aria-expanded={more} onClick={()=>details(!more)}><ListChecks size={19}/>{more?'收起题单':'预览与挑选'} · 已指定 {pins.length} 道</button>
       {more&&preview&&<div className="train-picker">
         <p className="train-tip">必练题会保留。其余 {Math.max(0,count-pins.length)} 道按开始时的学习情况调整。改变范围会清空指定题。</p>
         {preview.sample.map((v,i)=><div className="train-item" key={v.id}>
           <div><b>{i+1}. {v.label}</b><small>{v.lesson} · {v.lane} · {v.deep?'挑战':'基础'}</small><p>{v.prompt}</p>{v.body&&<p>{v.body}</p>}</div>
           <div className="train-buttons"><button disabled={!!changing} className="line" aria-pressed={pins.some(x=>x.id===v.id)} onClick={()=>select(v)}><Pin size={16}/>{pins.some(x=>x.id===v.id)?'已指定':'指定'}</button>
            <button className="line" onClick={()=>chooseSwap(changing?.id===v.id?undefined:v)}><RotateCw size={16}/>{changing?.id===v.id?'取消':'换题'}</button></div>
         </div>)}
         <h3>{changing?'请选择替换“'+changing.label+'”的题':'从题库中指定'}</h3>
         <div className="train-bank">{preview.choices.map(v=>{
           const yes=pins.some(x=>x.face===v.face)
           return <button key={v.id} aria-pressed={yes} disabled={changing?preview.sample.some(x=>x.face===v.face):!yes&&pins.length>=cfg.amount} onClick={()=>select(v)}>
             <b>{yes?'✓ ':''}{v.label}</b><small>{v.prompt} {v.body?.slice(0,50)}</small></button>})}</div>
         <div className="between"><button className="line" disabled={!off} onClick={()=>page(off-24)}>上一页</button><small>{Math.floor(off/24)+1} / {Math.max(1,Math.ceil(preview.available/24))}</small>
           <button className="line" disabled={off+24>=preview.available} onClick={()=>page(off+24)}>下一页</button></div>
       </div>}
     </section>}
     <Alert msg={error} retry={()=>refresh(rev+1)}/>
     {parent&&!!preview?.limit&&preview.planned>=preview.limit&&<p className="train-tip gold" role="status">这一天的家长任务共 {preview.planned} 项，{preview.planned>preview.limit?'超过':'已达到'}计划总量 {preview.limit} 项。会保留家长任务，暂停自动加题。</p>}
     {parent&&!cfg.ahead&&<a className="ai-anchor" href={'#parent/ai/new/topic/'+t.id+'/'+day+'/'+cfg.amount+'/'+encodeURIComponent(cfg.lane)+'/'+cfg.mode+'/'+(cfg.tables.join(',')||'-')+'/'+(cfg.book||'-')+'/'+(cfg.unit||'-')}>用这个范围智能出题 →</a>}
     <div className="train-actions">
       <div aria-live="polite">{saved?<b>{saved}</b>:preview?<><b>{count?'这组练 '+count+' 项':'这个范围暂时没有可练的题'}</b><small>{count===0?'试试别的小目标或调整范围':count<cfg.amount?'符合条件的内容只有 '+count+' 项，先练这些。':parent?'指定 '+pins.length+' 道 · 系统补 '+(count-pins.length)+' 道':'不用赶时间，想好了再答。'}</small></>:error?'请重新选择':'正在挑题…'}</div>
       {saved?<a href={'#parent/tasks/'+day+'/'+sub} className="primary">查看安排<ArrowRight size={20}/></a>:
         <button className="primary" disabled={!count||busy||!!changing||(parent&&!valid)} onClick={()=>parent?assign():learn?.({training:cfg})}>{busy?'保存中…':button}<ArrowRight size={20}/></button>}
     </div>
    </div>
 </div>
}


type RecordItem={work:string;target:string;topic:string;lane:string;label:string;result:string;day:string;level:number;
 selfmark?:string;verdict?:string;mistake?:string;checkText?:string;checked?:string;prompt:string;tries:number;lesson:string}
type Skill=RecordItem&{total:number;score:number;due:string;grade:string;history:RecordItem[];reason?:string;lastCheck?:RecordItem}
type Summary={day:string;limit:number;waiting:number;trend:{day:string;n:number}[];details:Skill[];ahead:RecordItem[];checks:string[];stats:{done?:number;independent?:number;helped?:number}}
function description(v:RecordItem){
 if(v.selfmark)return v.selfmark==='pass'?'自查会了':v.selfmark==='again'?'想再练一次':'已自查'
 return ({independent:'独立答对',helped:'提示后答对',corrected:'自己改对',explained:'看过讲解',open:'已练习',speak:'跟读完成'} as Record<string,string>)[v.result]||'已完成'
}
function verdict(v:RecordItem){
 return v.verdict==='pass'?'抽查通过':v.verdict==='again'?'抽查需再练'+(v.mistake?' · '+v.mistake:''):'尚未抽查'
}
export function TrainingReport({catalog,gate}:{catalog:Catalog;gate:Gate}){
 const [data,set]=useState<Summary>(),[error,fail]=useState(''),[busy,wait]=useState(false)
 const [limit,num]=useState(''),[query,find]=useState(''),[sub,pick]=useState('')
 const [notice,tell]=useState(''),[max,more]=useState(12),[only,filter]=useState(false)
 const [errors,mark]=useState<Record<string,string>>({})
 async function load(initial=false){
   try{fail('');const r=await api<Summary>('parent/training');set(r);if(initial)num(String(r.limit))}catch(e){fail(message(e))}
 }
 useEffect(()=>{void load(true)},[])
 async function change(path:string,payload:unknown,success:string){
    wait(true);fail('');tell('')
    try{await api('parent/training/'+path,payload);tell(success);await load()}catch(e){fail(message(e))}finally{wait(false)}
 }
 const topic=(id:string)=>catalog.training.find(x=>x.id===id)!
 function controls(v:Skill){
   const letters=Array.from(new Set((v.checkText||'').split('')))
   const send=(status:string)=>change('check',{epoch:gate.epoch,work:v.work,verdict:status,mistake:status==='again'?errors[v.work]||'':''},
     v.label+(status==='again'?' 已标记为需要巩固。':' 抽查通过。'))
   return <div className="check-row">
    {letters.length>0&&<div className="train-pills"><small>点选错字</small>{letters.map(ch=>
      <button key={ch} aria-pressed={errors[v.work]===ch} onClick={()=>mark({...errors,[v.work]:errors[v.work]===ch?'':ch})}>{ch}</button>)}</div>}
    <div className="train-buttons"><button className="line" disabled={busy} onClick={()=>send('again')}>再练一次</button>
     <button className="soft" disabled={busy||!!errors[v.work]} onClick={()=>send('pass')}><Check size={17}/>通过</button></div>
   </div>
 }
 if(!data)return error?<Alert msg={error} retry={()=>load(true)}/>:<Loading/>
 const due=data.details.filter(x=>(!sub||topic(x.topic)?.subject===sub)&&(!only||x.score<2)&&
    (x.label+x.lane+x.prompt+topic(x.topic)?.name).toLowerCase().includes(query.trim().toLowerCase()))
 const peak=Math.max(...data.trend.map(v=>v.n),1)
 return <section className="train train-report">
  <div className="between"><a className="train-back" href="#parent/report"><ArrowLeft size={18}/>学习简报</a>
    <button className="line" onClick={()=>load()}><RefreshCw size={17}/>刷新</button></div>
  <div className="between"><h1>专项学习简报</h1><a className="primary" href="#parent/training"><Plus size={19}/>布置专项</a></div>
  <Alert msg={error} retry={()=>load()}/>{notice&&<p className="train-success" role="status">{notice}</p>}
  <div className="train-stats">{[['今日完成',data.stats.done||0],['独立答对',data.stats.independent||0],['到期复测',data.waiting],['建议抽查',data.checks.length]].map(([k,v])=>
    <div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
  <p className="muted">专项按实际作答去重。自查、抽查和提前挑战不计入独立答对数。</p>
  <div className="parent-panel">
   <h2>建议抽查</h2>
   {!data.checks.length&&<p className="muted">目前没有待抽查项目。孩子练过拼读、听写或口语后，可以在这里核对。</p>}
   {data.checks.map(id=>{
     const v=data.details.find(d=>d.work===id)!
     return <div className="train-item" key={id}>
       <div><b>{v.label}</b><small>{v.lane} · {v.reason}</small><p>{description(v)} {v.lastCheck&&' · '+verdict(v.lastCheck)}</p></div>
       {controls(v)}
     </div>})}
  </div>
  <div className="parent-panel">
   <div className="between"><h2>每项本领</h2><span>{due.length} 项</span></div>
   <div className="train-pills">{['',...subkeys].map(s=><button key={s} aria-pressed={s===sub} onClick={()=>{pick(s);more(12)}}>{s?subjects[s as Subject]:'全部'}</button>)}</div>
   <div className="train-fields"><label>查找目标<input type="search" placeholder="字词、口诀或练法" value={query} onChange={e=>find(e.target.value)}/></label>
    <label className="check"><input type="checkbox" checked={only} onChange={e=>filter(e.target.checked)}/>只看需要巩固的内容</label></div>
   {!due.length&&<p className="muted">这个范围里还没有专项记录。</p>}
   {due.slice(0,max).map(v=>{
     const t=topic(v.topic)
     return <details className="train-evidence" key={v.target}><summary><span><b>{v.label}</b><small>{t.name} · {v.lane} · 练过 {v.total} 次</small></span>
       <span className={v.score<2?'low':'high'}>{v.grade}</span></summary>
       <p>建议复练 {v.due} {v.lastCheck?' · '+verdict(v.lastCheck):''}</p>
       <ol>{v.history.map(x=><li key={x.work}><b>{x.day}　{description(x)}</b>
        <small>{x.prompt}</small>
        <small>{x.level?'使用 '+x.level+' 级提示 · ':''}{x.tries?'作答 '+x.tries+' 次':''}{x.selfmark?verdict(x):''}</small></li>)}</ol>
       {v.selfmark&&controls(v)}
       {v.mistake&&<p>先写“{v.mistake}”，再听写完整词。已学的会写字会优先排进今天的推荐。 <a className="train-back" href={'#parent/training/c/write/'+data.day+'/'+encodeURIComponent('看拼音写字')+'/'+encodeURIComponent(v.mistake)}>单练“{v.mistake}” <ArrowRight size={17}/></a></p>}
       <a className="ai-anchor" href={'#parent/ai/new/work/'+v.work}>从这次作答出题 →</a>
       <a className="train-back" href={'#parent/training/'+t.subject+'/'+t.id+'/'+data.day+'/'+encodeURIComponent(v.lane)+'/'+encodeURIComponent(v.label.slice(0,50))}>安排同类练习 <ArrowRight size={17}/></a>
     </details>})}
   {max<due.length&&<button className="line" onClick={()=>more(max+20)}>再看 20 项</button>}
  </div>
  <section className="parent-panel"><h2>近七天完成量</h2><div className="train-trend">
    {data.trend.map(v=><div key={v.day}><b>{v.n}</b><i style={{height:Math.max(3,58*v.n/peak)}}/><small>{v.day.slice(5).replace('-','/')}</small></div>)}</div>
    <details className="train-evidence"><summary>最近的提前挑战 <b>{data.ahead.length} 项</b></summary>
     <ol>{data.ahead.map(x=><li key={x.work}>{x.day}　{x.label} · {description(x)}</li>)}</ol>
    </details>
  </section>
  <section className="parent-panel">
    <h2>三科每日计划总量</h2><p>0 表示沿用日常推荐量。家长任务优先，排满后暂停自动加题。孩子仍可自选加练。</p>
    <div className="train-fields"><label>每天最多安排几项<input type="number" min="0" max="60" value={limit} onChange={e=>num(e.target.value)}/></label>
     <button className="soft" disabled={busy||!/^\d+$/.test(limit)||Number(limit)>60} onClick={()=>change('limit',{amount:Number(limit)},'每日计划已更新。')}><Check size={18}/>保存总量</button>
    </div><small>当前设置　{data.limit||'沿用日常推荐量'}</small>
  </section>
 </section>
}

