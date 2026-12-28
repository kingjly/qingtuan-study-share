import {useEffect,useState,useRef,lazy,Suspense,type FormEvent} from 'react'
import {createRoot} from 'react-dom/client'
import {BookOpen,Flame,House,Compass,NotebookPen,Award,UsersRound,LockKeyhole,ArrowRight,RefreshCw,WifiOff} from 'lucide-react'
import {type Gate,type Activity,type Catalog,type Start,type Answer,type Home,go,message} from './model'
import {api,RequestError,pending,send,keep,remove} from './api'
import {ChildTutor} from './Tutor'
import {Training} from './Training'
import {Autumn} from './Autumn'
import {Literacy,Paper} from './Literacy'
import {Today,Explore,LessonView,Collection,Mistakes,Review} from './Child'
import {Alert,Loading,Back} from './ui'
import {Practice} from './Practice'
const Family=lazy(()=>import('./Family').then(m=>({default:m.Family})))
import {ToolEntry} from './Assist'
import './style.css'
const Toolbox=lazy(()=>import('./Toolbox'))
import './family.css'
import './training.css'
import './tutor.css'

const path=()=>window.location.hash.slice(1).split('/').map(t=>{try{return decodeURIComponent(t)}catch{return ''}})
const nav=[['today','今日学习',House],['explore','自由探索',Compass],['mistakes','错题本',NotebookPen],['collection','收集册',Award]] as const

function GatePage({gate,reload}:{gate:Gate;reload:()=>void}){
 const waiting=gate.state==='pending'
 return <main className="auth">
  <img alt="" src="/leaf.svg" width="84"/><h1>青团学堂</h1>
  {waiting?<><h2>请家长在电脑上确认</h2><p>在家长中心打开“家庭设置”，找到这组数字。</p>
   <div className="pin">{gate.pin}</div><p>正在等待确认，配对码 10 分钟内有效。</p>
   <button className="soft" onClick={reload}><RefreshCw/>刷新状态</button></>:
   gate.state==='setup'?<><p>请先在电脑上设置家长口令。</p><button className="soft" onClick={reload}>已经设置</button></>:
   <><p>这台设备的授权已失效。</p><button className="primary" onClick={()=>api('forget',{}).then(reload)}>重新申请</button></>}
 </main>
}
function Login({gate,reload}:{gate:Gate;reload:()=>void}){
 const [pin,type]=useState('')
 const [confirm,setConfirm]=useState('')
 const [busy,setBusy]=useState(false)
 const [error,setError]=useState('')
 async function submit(e:FormEvent){
  e.preventDefault()
  if(busy)return
  if(!gate.setup&&confirm!==pin){setError('两次口令不同，请再输入一次。');return}
  setBusy(true);setError('')
  try{
   await api('unlock',{pin,action:gate.setup?'unlock':'setup'})
   if(!gate.setup&&path()[1]!=='ai')go('parent/progress')
   reload()
  }catch(e){setError(message(e))}
  finally{setBusy(false)}
 }
 return <main className="auth">
  <img className="auth-logo" src="/leaf.svg" width="66" alt=""/>
  <h1>{gate.setup?'家长中心':'欢迎来青团学堂'}</h1>
  <p>{gate.setup?'输入家长口令，查看进度和安排任务。':'先设置一个仅家长知道的口令，再选三科的学校进度。'}</p>
  {gate.local&&gate.port!==gate.preferred&&<p className="alert">原端口 {gate.preferred} 被占用，已自动改用 {gate.port}。在家庭设置中可查看新地址。</p>}
  <form onSubmit={submit}>
   <label>{gate.setup?'家长口令':'设置口令 · 至少 6 个字符'}<input type="password" value={pin} onChange={e=>type(e.target.value)} minLength={6} maxLength={80} autoComplete={gate.setup?'current-password':'new-password'} required/></label>
   {!gate.setup&&<label>再输入一次<input type="password" value={confirm} onChange={e=>setConfirm(e.target.value)} autoComplete="new-password" required/></label>}
   <Alert msg={error}/>
   <button className="primary" disabled={busy}><LockKeyhole size={21}/>{busy?'正在确认…':gate.setup?'解锁':'设置口令并继续'}</button>
  </form>
  <Back to="today" label="进入孩子的学堂"/>
 </main>
}

function App(){
 const [route,navigate]=useState(path())
 const [stopped,stop]=useState(false)
 const stoppedRef=useRef(false)
 const [page]=route
 const [gate,setGate]=useState<Gate>()
 const [catalog,setCatalog]=useState<Catalog>()
 const [home,setHome]=useState<Home>()
 const [activity,setActivity]=useState<Activity>()
 const [error,warn]=useState('')
 const [fail,setFail]=useState('')
 const [status,statusText]=useState('')
 const [offline,lost]=useState(false)
 const [busy,setBusy]=useState(false)
 const [queued,setQueue]=useState(pending)
 const [changing,wait]=useState(false)
 const gateBusy=useRef(false),writing=useRef(false),opening=useRef(false)
 const authRevision=useRef(0),checkAgain=useRef(false)
 const queueRef=useRef(queued)
 const playBack=useRef('today')
 const logged=useRef<Gate|undefined>(undefined)
 const book=useRef<Catalog|undefined>(undefined)
 const lastPage=useRef(page)
 function changeQueue(next:Answer[]){queueRef.current=next;setQueue(next)}
 async function refresh(){
   const h=await api<Home>('home')
   if(!book.current||h.version!==book.current.version){
    const cat=await api<Catalog>('catalog')
    setCatalog(cat);book.current=cat
   }
   setHome(h)
   return h
 }
 async function boot(){
   if(stoppedRef.current)return
   if(gateBusy.current){checkAgain.current=true;return}
   gateBusy.current=true
   const revision=authRevision.current
   try{
    const info=await api<Gate>('gate')
    if(revision!==authRevision.current){checkAgain.current=true;return}
    if(info.parent&&path()[0]!=='parent'){
      info.parent=false
      void api('lock',{}).catch(()=>lost(true))
    }
    if(info.state!=='ok'){
      setHome(undefined);setActivity(undefined);setGate(info)
      setCatalog(undefined);book.current=undefined
      if(info.state==='revoked'){queueRef.current.forEach(remove);changeQueue([])}
    }else{
      const restored=logged.current?.epoch&&logged.current.epoch!==info.epoch
      const updated=book.current&&info.version!==book.current.version
      const active=path()[0]==='study'
      if(restored||updated){
        setActivity(undefined)
        if(active)warn(restored?'家庭记录已恢复，请重新打开课程。':'内容有更新，请重新打开课程。')
      }
      setGate(info)
      if(!active||!book.current||restored||updated||queueRef.current.length)await refresh()
      else{
        const assist=await api<Home['assist']>('assist/status')
        setHome(h=>h&&({...h,assist}))
      }
      if(queueRef.current.length&&!writing.current)void drain()
    }
    if(revision===authRevision.current)logged.current=info
    lost(false);setFail('')
   }catch(e){lost(true);setFail(message(e))}
   finally{gateBusy.current=false
     if(checkAgain.current){checkAgain.current=false;void boot()}
   }
 }
 function onHash(){
   const next=path()[0]
   if(lastPage.current==='parent'&&next!=='parent'){
     authRevision.current++
     setGate(g=>g?{...g,parent:false}:g)
     if(logged.current)logged.current={...logged.current,parent:false}
     void api('lock',{}).catch(()=>lost(true))
   }
   lastPage.current=next
   navigate(path())
   warn('')
   if(path()[0]!=='study'){setActivity(undefined);statusText('');if(logged.current?.state==='ok')void refresh().catch(()=>lost(true))}
   window.scrollTo(0,0)
 }
 useEffect(()=>{
   void boot()
   const visible=()=>{if(!document.hidden)void boot()}
   const monitor=setInterval(()=>{
    if(document.hidden)return
    void boot()
   },6000)
   const finish=()=>{stoppedRef.current=true;stop(true)}
   window.addEventListener('qt:stopped',finish)
   window.addEventListener('hashchange',onHash)
   window.addEventListener('qt:session',boot)
   window.addEventListener('online',visible)
   document.addEventListener('visibilitychange',visible)
   return ()=>{
    window.removeEventListener('qt:stopped',finish)
    clearInterval(monitor);window.removeEventListener('hashchange',onHash)
    window.removeEventListener('qt:session',boot);window.removeEventListener('online',visible)
    document.removeEventListener('visibilitychange',visible)
   }
 },[])
 async function learn(data:Start){
  if(opening.current||writing.current)return
  if(queueRef.current.length){warn('还有答案待保存。请先重连电脑。');return}
  opening.current=true;wait(true);warn('');statusText('')
  try{
   const result=await api<Activity>('study',data)
   if(path()[0]!=='study')playBack.current=window.location.hash.slice(1)||'today'
   setActivity(result);lost(false);void refresh().catch(()=>lost(true))
   if(path()[0]!=='study')go('study')
   else window.scrollTo(0,0)
  }catch(e){warn(message(e));if(e instanceof RequestError&&e.status===0)lost(true)}
  finally{opening.current=false;wait(false)}
 }
 async function drain(){
   if(writing.current||queueRef.current.length===0)return
   writing.current=true;setBusy(true)
   try{
    while(queueRef.current.length){
     const event=queueRef.current[0]
     const reply=await send(event)
     changeQueue(queueRef.current.slice(1))
     setActivity(a=>a&&({...a,questions:a.questions.map(q=>q.work===event.work?reply.question:q)}))
     statusText(reply.status==='changed'?'另一台设备已提交，已显示主机记录。':reply.status==='replayed'?'主机已确认这次答案。':'')
     warn('');lost(false);setFail('')
    }
    await refresh()
   }catch(e){
    if(e instanceof RequestError&&[400,404,409,410,422].includes(e.status)){
      changeQueue(queueRef.current.slice(1));warn(message(e))
      if([404,409,410].includes(e.status))setActivity(undefined)
    }else if(e instanceof RequestError&&[401,403].includes(e.status)){
      warn(message(e))
    }else{lost(true)}
   }finally{writing.current=false;setBusy(false)}
 }
 function dispatch(a:Answer){
  if(writing.current||queueRef.current.length)return
  if(!keep(a))warn('这台设备无法暂存。请等主机确认后再退出。')
  changeQueue([a])
  void drain()
 }
 const back=()=>go(playBack.current)
 const offlineBar=(offline||queued.length>0&&!busy)?<div className="offline" role="alert"><WifiOff size={20}/><span>{queued.length?'有 '+queued.length+' 次操作待保存，重连后自动重试。':'暂时连不上电脑。请保持主机开机，并连接同一个 Wi-Fi。'}</span><button onClick={()=>void boot()}>重连</button></div>:null
 if(stopped)return <main className="auth"><img src="/leaf.svg" width="76" alt=""/><h1>学堂已停止</h1><p>可以关掉这个页面。下次双击电脑上的青团学堂，就能继续学习。</p></main>
 if(!gate||gate.state==='ok'&&(!catalog||!home))return <main className="auth"><img src="/leaf.svg" alt="" width="76"/>{fail?<Alert msg={fail} retry={boot}/>:<Loading/>}</main>
 if(gate.state!=='ok')return <>{offlineBar}<GatePage gate={gate} reload={boot}/></>
 if(!catalog||!home)return null
 if(page==='parent')return <>{offlineBar}{!gate.parent?<Login gate={gate} reload={boot}/>:<Suspense fallback={<Loading/>}><Family route={route} catalog={catalog} gate={gate} reload={boot} day={home.day} home={home}/></Suspense>}</>
 if(page==='study')return <>{offlineBar}{activity?<Practice key={activity.plan.id} activity={activity} home={home} catalog={catalog} learn={learn} back={back} dispatch={dispatch} update={question=>setActivity(a=>a&&({...a,questions:a.questions.map(v=>v.work===question.work&&v.revision<=question.revision?question:v)}))}
   refresh={()=>void refresh().catch(()=>lost(true))} busy={busy||!!queued.length} status={status} warning={error} offline={offline}/>:<main className="auth">
   <h1>回到学堂</h1><Alert msg={error}/>{home.resume&&<button className="primary" onClick={()=>learn({resume:true})}>继续学习 <ArrowRight/></button>}<Back to="today" label="回到今天"/></main>}</>
 const active=page==='tools'||page==='training'||page==='lesson'||page==='review'||page==='words'||page==='paper'||page==='autumn'?'explore':page||'today'
 const props={catalog,home,learn}
 const lesson=catalog.lessons.find(l=>l.id===route[1])
 return <>
  <header className="site-header">
   <div className="header-inner">
    <a className="brand" href="#today"><img src="/leaf.svg" width="47" height="47" alt=""/>青团学堂</a>
    <nav aria-label="学习区">{nav.map(([to,label,Icon])=><a key={to} href={'#'+to} aria-current={to===active?'page':undefined}><Icon size={21} />{label}</a>)}</nav>
    <a className="family-link" href="#parent"><UsersRound size={20}/>家长中心</a>
   </div>
  </header>
  {offlineBar}
  <main className="child">
   <Alert msg={error} retry={()=>{warn('');void boot()}}/>
   {home.assist?.mode==='quiz'?<section className="empty qt-locked"><h2>独立小测还在进行</h2><p>交卷后再查资料、看讲解吧。</p><button className="primary" onClick={()=>learn({resume:true})}>回到小测 <ArrowRight/></button></section>:
    page==='tools'?home.assist&&home.assist.mode!=='free'?<section className="empty qt-locked"><h2>{home.assist.mode==='paper'?'交卷后再查吧':'你还有题目正在做'}</h2>
      <p>{home.assist.mode==='practice'?'回到题目可以用“随手查”，草稿和提示会留在这道题里。':'先听一听，写下来，再核对。'}</p>
      {home.resume&&<button className="primary" onClick={()=>learn({resume:true})}>继续学习</button>}<Back to="today"/></section>:
     <Suspense fallback={<Loading/>}><Toolbox entry={sub=><ToolEntry home={home} key={sub} initial={sub}/>} key={route.join('/')} initial={route.slice(1).join('/')} onBack={()=>go(route[1]?'explore/'+route[1]+'a':'today')}/></Suspense>:
    page==='coach'?<ChildTutor learn={learn}/>:page==='lesson'&&lesson?<LessonView {...props} lesson={lesson}/>:page==='explore'?<Explore {...props} route={route}/>:
    page==='training'?<Training {...props} route={route} key={route.join('/')+gate.epoch}/>:
    page==='paper'?<Paper route={route} catalog={catalog} key={route.join('/')+gate.epoch}/>:
    page==='autumn'?<Autumn {...props} route={route} key={route[1]||'ca'}/>:
    page==='words'?<Literacy {...props} route={route} key={route.join('/')+gate.epoch}/>:
    page==='review'?<Review {...props} route={route} key={route[1]||'ca'}/>:
    page==='collection'?<Collection home={home}/>:page==='mistakes'?<Mistakes {...props}/>:<Today {...props}/>}
  </main>
  {changing&&<div className="busy-msg" role="status">正在打开…</div>}
 </>
}
createRoot(document.getElementById('root')!).render(<App/>)

