import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Mascot,Picture,Diagram} from '../client/src/Art'

function Task({q,id,answer}){
 const label=x=>String.fromCharCode(65+q.options.indexOf(x))
 const order=q.kind==='order', oral=q.kind==='open'
 const key=order?q.answer.split(' → ').map(label).join(' → '):q.answer
 return <section className={q.art?'illustrated':''}>
   <span className="index">{id}</span>
   {answer?<div>
     <strong>{oral?'参考说法　'+q.model:key}</strong>
     <p>{q.why}</p>
   </div>:<div>
     <strong>{order?'听一听，把图下的字母按顺序写在横线上。':q.prompt}</strong>
     {q.body&&<p>{q.body}</p>}
     {order&&<div className="sequence">{q.options.map(v=><div key={v}><Picture name={q.pictures[v]}/>{label(v)}</div>)}<span>{q.options.map(()=> '____').join('  ')}</span></div>}
     {q.fields?.map((f,i)=><div className="item-line" key={i}>
       <b>{'①②③④'[i]} {f.label}</b>　{f.options.length?f.options.map((opt,k)=><span key={k}>○ {opt}　</span>):' __________'}
     </div>)}
     {q.art&&<aside><Diagram spec={q.art}/></aside>}
     {oral&&<div className="oral">和家人一起完成　 □ 说清楚了　　 □ 再试一次</div>}
   </div>}
 </section>
}

function Apply({q,id}){
 return <section><span className="index">{id}</span>
  <div><strong>{q.topic}</strong><p>{q.body}</p>
   {q.spell&&<div className="spell">{q.spell.map(s=><div key={s}>{s}<div><i/><i/></div></div>)}</div>}
   {q.space&&<div className="columns"><div/><div/></div>}
   {q.draw&&<div className="drawing">{q.draw.map(v=><div key={v}>{v}</div>)}</div>}
   {q.lines&&Array.from({length:q.lines},(_,i)=><div className="writing" key={i}/>)}
   {q.check&&<div className="oral"><p>□ {q.check}</p><p>□ 自己说好了　　 □ 提醒后说好了　　 □ 下次再试</p></div>}
  </div>
 </section>
}

function Page({subject,items,answer,form,start,page,extra}){
 const plus=start===12
 const kind=answer?'家庭核对页':plus?'加练页':'期末闯关'
 return <article className={'sheet'+(answer?' keys':'')+(plus?' extension':'')+(answer&&extra?' lastkeys':'')}>
   <header><Mascot size={52}/><div><small>青团学堂　 /　 二年级上册</small>
    <h1>{subject}　{kind} · {form}组</h1></div>
    <span>{answer?'只供家长查看':'日期　____ 月 ____ 日'}</span></header>
   <div className="tip">{plus?'这一页没有选项，选一项试试。完成后请家人一起核对，想想还有哪一步能说得更清楚。':answer?(subject==='英语'?'听力题先读英文两遍，稍作停顿。也可在平台上播放。对话允许其他合适的说法。':'每小问分别核对，鼓励孩子说出理由。口头活动看要点，参考说法可以换。'):
      (subject==='英语'?'请家人读听力或在平台播放。选一选，排一排，再一起演一演。':subject==='数学'?'把每一步算在空白处。带圈的选项请圈出答案，别忘了检查单位。':'先读题，再圈出合适的答案或填数。遇到阅读题，用笔画出你的依据。')}</div>
   <main>{items.map((q,i)=>plus?<Apply key={i} q={q} id={i+13}/>:<Task key={i} q={q} answer={answer} id={i+start+1}/>)}</main>
   {answer&&extra&&<div className="extra-answer"><strong>加练页 · 核对要点</strong>{extra.map((q,i)=><p key={i}><b>{13+i}　</b>{q.key}</p>)}</div>}
   <footer><span>家庭原创练习　 /　 {answer?'核对后与孩子一起订正':'答案从第 9 页开始，交给家长保管'}</span><span>{form}组　 ·　 {page} / 12</span></footer>
 </article>
}
const root=createRoot(document.querySelector('#root'))
window.paint=({subject,forms,extras})=>{
 let pages=[]
 for(const answer of [false,true]){
   const n=answer?6:4
   forms.forEach((items,i)=>{
     for(let start=0;start<items.length;start+=n){
       pages.push(<Page key={pages.length} page={pages.length+1} subject={subject} answer={answer} items={items.slice(start,start+n)} extra={answer&&start===6?extras[i]:null} form={'甲乙'[i]} start={start}/>)
     }
     if(!answer)pages.push(<Page key={pages.length} page={pages.length+1} subject={subject} answer={false} items={extras[i]} form={'甲乙'[i]} start={12}/>)
   })
 }
 flushSync(()=>root.render(pages))
}
