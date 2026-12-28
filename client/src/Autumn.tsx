import {useEffect,useState} from 'react'
import {ArrowRight,Flag,BookOpen,MessageCircle,Compass,PencilLine,CheckCircle,Printer,Star,ChevronRight} from 'lucide-react'
import {go,group,type Round} from './model'
import {Back,Meter} from './ui'
import {SubjectSwitch,type ChildProps} from './Child'
import './autumn.css'

export function Autumn({home,catalog,learn,route}:ChildProps&{route:string[]}){
 const book=Object.hasOwn(catalog.rounds,route[1])?route[1]:'ca'
 const sub=catalog.books[book].subject
 const data=catalog.rounds[book]
 const courses=catalog.lessons.filter(l=>l.book===book)
 const at=home.positions[sub]
 const canLimit=!!at&&courses.some(l=>l.id<=at)&&!home.conflicts.includes(book)
 const units=group(courses,l=>l.code.slice(0,4))
 const [scope,select]=useState(Object.hasOwn(units,route[2])?route[2]:canLimit&&route[2]!=='book'?'class':'book')
 const [limit,pick]=useState([10,15].includes(+route[3])?+route[3]:5)
 const id=scope==='class'&&!canLimit?'book':scope
 const entries=Object.entries(data)
 const day=home.roundResults
 const target=(item:string)=>id==='book'||(id==='class'?catalog.sourceLessons[item]<=at!:catalog.sourceLessons[item].startsWith(id))
 const topics=entries.filter(([,v])=>!v.fixed)
 const forms=entries.filter(([,v])=>v.fixed)
 const parent=home.tasks.some(t=>t.source==='parent'&&t.done<t.total)
 const count=(seq:string[])=>seq.filter(k=>day[k]).length
 const active=topics.filter(([,v])=>v.items.some(target))
 useEffect(()=>{history.replaceState(null,'','#autumn/'+book+'/'+id+'/'+limit)},[book,id,limit])
 function start(series:string,fixed=false){
  learn({mix:book,scope:fixed?'book':id,series,limit})
 }
 function topic([k,v]:[string,Round],n:number){
  const ids=v.items.filter(target)
  const done=count(ids)
  const next=home.resume
  const saved=next?.series===k&&next.book===book&&next.scope===id&&next.limit===limit?next:null
  const Icon=k==='talk'?MessageCircle:[PencilLine,Compass,BookOpen][n%3]
  return <div className="focus-track" key={k}>
   <div className="track-icon"><Icon size={23}/></div>
   <div><h3>{v.title}</h3><p>{v.desc}</p><Meter done={done} total={ids.length}/><small>今天完成 {done} / {ids.length} 项</small></div>
   <button className="soft" disabled={done===ids.length} onClick={()=>start(k)}>{done===ids.length?'已完成':saved?'接着练':'练 '+Math.min(limit,ids.length-done)+' 项'}{done===ids.length?<CheckCircle size={18}/>:<ArrowRight size={18}/>}</button>
  </div>
 }
 return <div className={'autumn '+sub}>
   <div className="heading page-title"><h1>上册专项与期末闯关</h1><Back to={'review/'+book+'/'+id} label="常规复习"/></div>
   <div className="between"><SubjectSwitch value={sub} choose={v=>{if(v!=='all'&&v!==sub)go('autumn/'+v+'a')}}/></div>
   {parent&&<a className="priority" href="#today"><Flag size={18}/>先看看家长布置的任务<ChevronRight size={17}/></a>}
   <div className="autumn-grid">
    <section className="focus-area">
     <h2>我想专练一项</h2>
     <div className="focus-config">
      <select aria-label="专项范围" value={id} onChange={e=>select(e.target.value)}>
       {canLimit&&<option value="class">跟着课堂</option>}
       <option value="book">{catalog.books[book].name} · 整册</option>
       {Object.entries(units).filter(([u])=>topics.some(([,v])=>v.items.some(k=>catalog.sourceLessons[k].startsWith(u)))).map(([u,v])=><option value={u} key={u}>{v[0].unit}</option>)}
      </select>
      <select aria-label="专项题量" value={limit} onChange={e=>pick(+e.target.value)}>
       {[5,10,15].map(n=><option value={n} key={n}>每组 {n} 项</option>)}
      </select>
     </div>
     {active.map(topic)}
     {!active.length&&<p className="focus-empty">目前这个范围没有对应的专项。先练学过的课，或换到整册试试。<button className="line" onClick={()=>select('book')}>看整册</button></p>}
     <p className="focus-note">刚做过的题会自动跳过。口头活动和动手操作请家人一起核对。</p>
    </section>
    <section className="form-area">
     <h2>来闯一闯整册</h2>
     <p>每组 10 道练习，穿插 2 项家庭活动。两组题不同，随时可以停下来。</p>
     {at&&courses.some(l=>l.id>at)&&<p className="notice-range">包含课堂还没学到的内容，可先做专项。</p>}
     {forms.map(([k,r],i)=>{
       const done=count(r.items)
       const solo=r.items.filter(v=>day[v]==='independent').length
       const checked=r.items.filter(v=>day[v]==='open').length
       return <div className="final-form" key={k}>
         <div className="form-title"><span><Star size={20}/>{r.title}</span><b>{done} / 12</b></div>
         <div className="form-stages" aria-label="今日完成情况">{r.items.map((v,j)=><i data-done={!!day[v]} key={v}>{j+1}</i>)}</div>
         <p>今天独立答对 {solo} 道 · 自查 {checked} 项</p>
         <button className={i?'line':'primary'} onClick={()=>start(k,true)}>{done===12?'回顾':done?'继续':'挑战'}{i?'乙':'甲'}组<ArrowRight size={18}/></button>
       </div>
     })}
     <p className="focus-note">含家庭活动的闯关由家人陪练。当天在专项或本课做过的同一道题，会在这里一起点亮。</p>
     <a className="print-hub" href={'/booklets/'+book+'.pdf'} target="_blank" rel="noopener"><Printer size={19}/>打印练习与家庭核对页<ChevronRight size={17}/></a>
     <p className="booklet-note">第 4、8 页另有{sub==='c'?'看拼音写词语和写话':sub==='m'?'竖式验算和列式说理':'听音画图和角色对话'}。第 9 页起请交给家长。</p>
    </section>
   </div>
   {sub==='c'&&<a className="term-entry" href={'#words/ca/'+id}><BookOpen/><div><b>字词单独练</b><small>会认、会写和老师听写单分开记录。</small></div><ChevronRight/></a>}
 </div>
}

