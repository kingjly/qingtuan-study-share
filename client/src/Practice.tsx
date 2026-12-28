import {useEffect,useRef,useState,type FormEvent} from 'react'
import { ArrowLeft, ArrowRight, Check, CircleCheck, Lightbulb, RefreshCw, Sparkles, CheckCircle, ListRestart, BookOpen, AlarmClock, Star, ClipboardCheck,Shuffle } from 'lucide-react'
import {type Activity,type Catalog,type Question,type Answer,type Reply,type Home,type Learn,type Clip,outcomes,go,subjects,stages} from './model'
import {PracticeCoach,ReviewCoach} from './PracticeCoach'
import { Shape, shapeNames } from './Diagrams'
import { Diagram, Mascot, Picture } from './Art'
import { Listen,Meter,Alert } from './ui'
import { api, identifier } from './api'
import {AssistantBar} from './Assist'
import {message} from './model'

function Poem({q}:{q:Question}){
 const [mask,set]=useState(false)
 const [revealed,reveal]=useState<number[]>([])
 const [tone,spell]=useState(false)
 const toggle=(i:number)=>reveal(prev=>prev.includes(i)?prev.filter(k=>k!==i):[...prev,i])
 return <section className="poem">
   <div className="between">
    <div className="tabs">
      <button aria-pressed={!mask} onClick={()=>set(false)}>跟着读</button>
      <button aria-pressed={mask} onClick={()=>{set(true);reveal([])}}>试着背</button>
    </div>
    <label className="check"><input type="checkbox" checked={tone} onChange={e=>spell(e.target.checked)}/>看拼音</label>
   </div>
   {mask&&<p className="muted">先试着背。轻点诗句能打开或藏起这一行。</p>}
   {q.audio.map((line,i)=>{
      const hidden=mask&&!revealed.includes(i)
      const words=hidden?line.text?.slice(0,1)+String(line.text?.slice(1)).replace(/[一-鿿]/g,'﹍'):line.text
      const content=<><b>{words}</b>{tone&&!hidden&&<small>{line.translation}</small>}</>
      return <div className="verse" key={line.src}>
       {mask?<button className="show-line" aria-expanded={!hidden} onClick={()=>toggle(i)}>{content}</button>:<div>{content}</div>}
       <Listen clip={hidden?{...line,text:undefined}:line} label={'听第'+(i+1)+'句'}/>
      </div>
    })}
   {mask&&<button className="soft" onClick={()=>{set(false);reveal([])}}>打开原诗核对</button>}
 </section>
}
function Dictation({clips,submit}:{clips:Clip[];submit?:()=>Promise<Clip[]>}){
 const [answers,answer]=useState<Clip[]>()
 const [err,fail]=useState('')
 async function reveal(i:number,shown:boolean){
  if(!shown&&!answers&&submit){
   try{answer(await submit());fail('')}catch(e){fail(message(e));return}
  }
  open(shown?revealed.filter(v=>v!==i):[...revealed,i])
 }
 const [revealed,open]=useState<number[]>([])
 return <div className="dictation"><Alert msg={err}/>{(answers||clips).map((clip,i)=>{
  const shown=revealed.includes(i)
  return <div className="dictate" key={clip.src+i}>
   <div><b>第 {i+1} 个</b><Listen clip={shown?clip:{src:clip.src,lang:clip.lang}} label="听词语"/></div>
   <button className="line" aria-expanded={shown}
      onClick={()=>void reveal(i,shown)}>
     {shown?'藏起来':'写好后核对'}
   </button>
   {shown&&<p><strong>{clip.text}</strong> {clip.translation}</p>}
  </div>
 })}</div>
}
function Clips({q,epoch}:{q:Question;epoch:string}){
 const [position,pick]=useState(0)
 if(!q.audio.length)return null
 if(q.dictation)return <Dictation clips={q.audio} submit={q.result?undefined:async()=>(await api<{audio:Clip[]}>('assist/paper',{epoch,work:q.work,revision:q.revision})).audio}/>
 if(q.poem)return <Poem q={q}/>
 if(q.deck){
   const card=q.audio[position]
   const picture=card.translation&&q.pictures?.[card.translation]
   return <div className="deck">
    {q.audio.length>6&&<div className="deck-picker">
      <select aria-label="直接选一张词卡" value={position} onChange={e=>pick(Number(e.target.value))}>
       {q.audio.map((v,i)=><option key={v.src+i} value={i}>{i+1}　{v.text}</option>)}
      </select>
      <button className="line" onClick={()=>pick((1+position+Math.floor(Math.random()*(q.audio.length-1)))%q.audio.length)}>
       <Shuffle size={18}/>抽一张</button>
    </div>}
    <div className="cardface" key={card.src}>
     {picture&&<Picture name={picture}/>}
     <b lang="en">{card.text}</b>
     <details><summary>看中文意思</summary><strong>{card.translation}</strong></details>
     <Listen clip={card} label="听单词"/>
    </div>
    <div className="buttons">
     <button className="soft" onClick={()=>pick((position+q.audio.length-1)%q.audio.length)}><ArrowLeft size={17}/>上一张</button>
     <span>{position+1} / {q.audio.length}</span>
     <button className="soft" onClick={()=>pick((position+1)%q.audio.length)}>下一张<ArrowRight size={17}/></button>
    </div>
   </div>
 }
 if(q.listen)return <div className="hear"><Listen clip={q.audio[0]}/>{q.audio[0].text&&<b lang={q.audio[0].lang}>{q.audio[0].text}</b>}</div>
 return <div className="lines">{q.audio.map((a,i)=>
  <div className="spoken" key={a.src+i}>
   {a.translation&&q.pictures?.[a.translation]&&<Picture name={q.pictures[a.translation]}/>}
   <div><b lang={a.lang==='en'?'en':'zh'}>{a.text}</b>{a.translation&&<span>{a.translation}</span>}</div>
   <Listen clip={a} label="听示范"/>
  </div>)}</div>
}

import {Fields,SEP} from './Fields'

type StudyProps={activity:Activity;catalog:Catalog;home:Home;learn:Learn;back:()=>void;
  dispatch:(a:Answer)=>void;update:(question:Question)=>void;refresh:()=>void;busy:boolean;status:string;warning:string;offline:boolean}

export function Practice({activity,catalog,home,learn,back,dispatch,busy:externalBusy,status,warning,offline,update,refresh}:StudyProps){
 const {questions,plan}=activity
 const quiz=plan.quiz
 const [saved,save]=useState<Record<string,string>>(()=>Object.fromEntries(questions.filter(q=>q.quizDraft).map(q=>[q.work,q.quizDraft!])))
 const [saving,wait]=useState(false),[problem,report]=useState(''),[finished,score]=useState<Question[]>()
 const [leave,askLeave]=useState(false)
 const [draftInput,accept]=useState<{work:string;value:string}>()
 const busy=externalBusy||saving
 const first=questions.findIndex(q=>!q.result&&!q.quizDraft)
 const [idx,setIndex]=useState(first<0?questions.length:first)
 const [chosen,set]=useState('')
 const [solo,setSolo]=useState(false)
 const [filled,fill]=useState(0)
 const [steps,sort]=useState<string[]>([])
 const [read,checked]=useState(false)
 const [revealed,reveal]=useState<{work:string;why:string;clip?:Clip;model?:string}>()
 const [coachWork,setCoachWork]=useState<Set<string>>(()=>new Set())
 function rememberCoach(work:string){setCoachWork(prev=>new Set(prev).add(work))}
 const [showErr,failReveal]=useState('')
 async function openSolution(work:string){
   failReveal('')
   try{const r=await api<{why:string;clip?:Clip;model?:string}>(q.paper?'assist/paper':'training/reveal/'+work,q.paper?{work,epoch:activity.epoch,revision:q.revision}:undefined);reveal({...r,work})}
   catch{failReveal('暂时没有连上主机，请再试一次。')}
 }
 const l=catalog.lessons.find(v=>v.id===(questions[idx]?.lesson||plan.lesson))
 const review=plan.source==='mix'
 const nextEl=useRef<HTMLFormElement>(null)
 const focus=useRef<HTMLHeadingElement>(null)
 const q=questions[idx]
 const done=quiz?Object.keys(saved).length:questions.filter(q=>q.result).length
 const all=questions.length
 const ended=idx>=all
 const goNext=()=>{
   const n=questions.findIndex((v,i)=>!v.result&&i>idx)
   const left=questions.findIndex(v=>!v.result)
   setIndex(n!==-1?n:left!==-1?left:all)
   set('');sort([]);fill(0);checked(false);setSolo(false)
 }
 useEffect(()=>{window.scrollTo(0,0);focus.current?.focus({preventScroll:true})},[idx])
 useEffect(()=>{
  if(!q)return
  set(saved[q.work]||'');sort(q.kind==='parts'?((saved[q.work]||q.last)?.split(SEP)||q.fields!.map(()=>'')):q.kind==='order'&&saved[q.work]?saved[q.work].split(' → '):[]);fill(0)
  if(q.revision>0)setTimeout(()=>{
   const panel=nextEl.current
   if(panel && panel.getBoundingClientRect().bottom>window.innerHeight-16){
    panel.scrollIntoView({block:'nearest'})
   }
  },60)
 },[q?.tries,q?.work])
 async function saveQuiz(){
   if(!quiz||busy||!canSend)return
   wait(true);report('')
   try{
    const r=await api<{answers:Record<string,string>}>('quiz/save',{quiz,work:q.work,epoch:activity.epoch,answer:reply})
    save(r.answers)
    const next=questions.findIndex(v=>!r.answers[v.work])
    setIndex(next<0?all:next)
   }catch(e){report(message(e))}finally{wait(false)}
 }
 async function handIn(abandon:boolean){
   if(!quiz||busy)return
   wait(true);report('')
   try{
    const r=await api<{questions:Question[];abandoned:boolean}>('quiz/submit',{quiz,epoch:activity.epoch,abandon})
    refresh()
    if(r.abandoned)back()
    else {score(r.questions);setIndex(all);window.scrollTo(0,0)}
   }catch(e){report(message(e))}finally{wait(false)}
 }
 function useText(value:string,index:number){
   if(!q||busy||q.result)return '这道题已经变了，请重新看看。'
   const selected=(list:string[])=>list.find(o=>o.trim().toLowerCase()===value.trim().toLowerCase())||
    (/^[A-D]$/i.test(value)?list[value.toUpperCase().charCodeAt(0)-65]:undefined)
   if(q.kind==='number')set(value)
   if(q.kind==='parts'){
    const options=q.fields![index].options
    const answer=options.length?selected(options):value
    if(!answer)return '没找到这个选项，请自己点一下。'
    sort(old=>old.map((v,i)=>i===index?answer:v))
   }
   if(q.kind==='choice'||q.kind==='order'){
    const pick=selected(q.options||[])
    if(!pick)return '请说选项里的内容，或自己点一下。'
    if(q.kind==='order')sort(arr=>arr.includes(pick)?arr:[...arr,pick])
    else set(pick)
   }
   if(q.kind==='speak')return '对照原句读一遍吧。转写只供自己核对。'
   if(q.kind==='open'){accept({work:q.work,value});return '想法已经写好了。再对照题目检查一下。'}
   return '已填入。请看一眼，再点确定。'
 }
 const remaining=home.tasks.filter(t=>t.done<t.total&&t.id!==plan.id)
 const next=remaining[0]
 const formDone=!!q?.result
 const self=q?.kind==='speak'||q?.kind==='open'
 const reply=q?.kind==='parts'&&steps.length===q.fields?.length&&steps.every(Boolean)?steps.map((v,i)=>q.fields![i].options.length?v:String(Number(v))).join(SEP):q?.kind==='order'?steps.join(' → '):chosen
 function submit(how:Answer['how'],mark=''){
   if(!q||busy)return
   dispatch({id:identifier(),epoch:activity.epoch,work:q.work,revision:q.revision,how,answer:how==='try'?reply:mark,solo})
 }
 function trySubmit(e:FormEvent){
   e.preventDefault()
   if(busy||formDone||!q)return
   if(quiz){void saveQuiz();return}
   if(q.level===3||self){if(read)submit('finish')}
   else if(canSend)submit('try')
 }
 const assisted=!!q?.hint
 const changed=!!q?.last&&!!reply&&q.last===(q.kind==='number'?String(Number(reply)):reply)
 const canSend=!!reply&&!changed&&(q?.kind!=='order'||steps.length===q.options?.length)
 const showExplain=q?.level===3&&!formDone
 const coach=q&&!quiz&&!q.paper&&<PracticeCoach draftInput={draftInput} q={q} onAsked={rememberCoach} epoch={activity.epoch} enabled={!!home.tutor}
   offline={offline} busy={busy} shown={self?revealed?.work===q.work:showExplain}/>
 const art=q?.art
 const pickShape=art?.type==='shapes'&&art.values.length===3&&q.options?.every(o=>shapeNames.includes(o))
 const ok=formDone&&q.result!=='explained'
 const media=q?.audio.length>0
 if(!l)return <main className="auth"><h1>课本有更新</h1><p>请从今天的任务重新打开。</p><button className="primary" onClick={()=>go('today')}>回到今天</button></main>
 return <main className={'play '+l.subject}>
  <header className="play-top">
   <button className="back" onClick={back}><ArrowLeft size={21}/>退出</button>
   <div><b>{subjects[l.subject]} · {quiz?'独立小测':plan.training?plan.caption:plan.series?plan.caption.split(' · ').slice(1).join(' · '):review?'期末复习':stages[plan.stage]}</b><span>{l.title}</span></div>
   <div className="play-count"><Meter done={done} total={all}/><strong>{Math.min(idx+1,all)} / {all}</strong></div>
  </header>
  {warning&&<Alert msg={warning}/>}
  {problem&&<Alert msg={problem}/>}
  {quiz&&!finished&&<section className="qt-quiz">
    <div className="qt-row"><b>已保存 {done} / {all}</b><small>交卷后看对错</small><button className="line" onClick={()=>askLeave(!leave)}>放弃小测</button></div>
    {leave&&<div className="qt-row qt-ask">这次作答将丢弃，不计入成绩。<button type="button" onClick={()=>askLeave(false)}>继续做</button><button type="button" disabled={busy} onClick={()=>handIn(true)}>确认放弃</button></div>}
    <div className="qt-row">{questions.map((v,i)=><button key={v.work} disabled={busy} aria-label={'第 '+(i+1)+' 题'} aria-pressed={i===idx} onClick={()=>{setIndex(i);report('')}}>{i+1}{saved[v.work]&&<Check size={15}/>}</button>)}</div>
  </section>}
  {quiz&&ended?<section className="finish">
   <Mascot size={95} happy/><h1>{finished?'小测已交卷':'写好啦，检查一下吧'}</h1>
   {!finished?<><p>想改答案可以点上面的题号。提交后再看讲解。</p><button type="button" className="primary" disabled={busy||done!==all} onClick={()=>handIn(false)}>确认交卷</button></>:
    <><p>独立答对 {finished.filter(v=>v.result==='independent').length} / {all} 题</p>
    <button type="button" className="primary" onClick={()=>go('today')}>回到今天</button>
    <div className="qt-exam-summary">{finished.map((v,i)=><article key={v.work}><b>{i+1}. {v.prompt}</b>
     <p>我的答案　{v.last}　{v.result==='independent'?'✓ 答对了':'再想一想'}</p>{v.fields?.map((f,j)=><p key={j}>{f.label}　{v.answer?.split(SEP)[j]}</p>)}<p>{v.why}</p>
     <AssistantBar q={v} home={home} update={update} fill={()=>''}/></article>)}</div></>}
  </section>:ended?<section className="finish">
    <div className="cheer"><Sparkles size={35}/><Mascot size={124} happy/><Sparkles size={30}/></div>
    <h1 ref={focus} tabIndex={-1}>这一关完成啦！</h1>
    <p>{review||plan.training?plan.caption:l.topic} · {done} 项已完成</p>
    {plan.training&&<p className="train-finish">{plan.ahead?'你提前探索了新知识！课堂进度保持不变。':
      questions.some(v=>v.level>0||v.tries>1)?'用过提示的内容，下次再自己试一次。':'今天的练习记好啦。隔天换一题，看看还记不记得。'}</p>}
    <div className="chips">{Object.entries(outcomes).map(([key,value])=>{
       const n=questions.filter(q=>q.result===key).length
       return n>0&&<span key={key}>{value} {n}</span>
    })}</div>
    {questions.some(q=>q.result==='explained')&&<p>看过讲解的题，之后换一道再练。</p>}
    <div className="remaining">{next?'今日还剩 '+remaining.length+' 关':'今天的关卡都完成了，休息一下吧。'}</div>
    <div className="buttons">
     {next&&<button className="primary" onClick={()=>learn({task:next.id})}>下一关 · {subjects[next.lesson[0] as keyof typeof subjects]}<ArrowRight/></button>}
     <button className={next?'soft':'primary'} onClick={()=>go('today')}>回到今天</button>
     {plan.training&&<button className="line" onClick={()=>go('training/'+l.subject+'/'+plan.training)}>回专项训练</button>}
     {plan.series?<button className="line" onClick={()=>go('autumn/'+plan.book+'/'+plan.scope+'/'+plan.limit)}>回到专项与闯关</button>:review&&<button className="line" onClick={()=>go('review/'+plan.book+'/'+plan.scope+'/'+(plan.mode||'mix')+'/'+(plan.limit||5))}>回到期末复习</button>}
     {plan.source==='free'&&<button className="line" onClick={back}>回到本课</button>}
    </div>
    <details className="review-done"><summary>看看刚才学了什么</summary>
      {questions.map(a=><div key={a.id}>{review&&<p className="muted">{catalog.lessons.find(l=>l.id===a.lesson)?.title}</p>}<b>{a.prompt}</b>{a.fields&&<ol>{a.fields.map((f,i)=><li key={i}>{f.label}　{a.answer?.split(SEP)[i]}</li>)}</ol>}<p>{a.why}</p>{a.answer&&!a.fields&&<small>{a.answer}</small>}<ReviewCoach q={coachWork.has(a.work)?{...a,hasCoach:true}:a} epoch={activity.epoch}/></div>)}
    </details>
  </section>:
  <section className="question" key={q.work}>
   <div className="skill-label"><span>{plan.ahead?'提前挑战 · ':q.challenge?'挑战 · ':''}{q.skill}</span>
     {q.readQuestion&&<div className="read-question"><Listen compact clip={{lang:'zh',src:q.readQuestion}} label="听题"/></div>}
     {plan.note&&plan.source==='parent'&&<small>家长留言　{plan.note}</small>}</div>
   <h1 tabIndex={-1} ref={focus}>{q.prompt}</h1>
   {q.wordPicture&&<div className="train-picture"><Picture name={q.wordPicture}/></div>}
   {q.body&&<div className="passage">{q.body}</div>}
   {art&&!pickShape&&<div className="diagram"><Diagram spec={art} filled={filled} onFill={formDone||showExplain?undefined:fill}/></div>}
   {media&&<Clips q={q} epoch={activity.epoch}/>}
   <AssistantBar home={home} q={q} update={update} quiz={!!quiz} fill={useText} disabled={busy}/>
   {q.kind==='open'&&draftInput?.work===q.work&&<p className="qt-draft">我的想法　{draftInput.value}</p>}
   {q.kind==='parts'&&<Fields q={q} values={steps} edit={sort} busy={busy}/>}
   {q.model&&<details className="family-example"><summary>说好后，和家人核对</summary><p>{q.model}</p>{q.samples?.[q.model]&&<Listen label="听例句" clip={{lang:'en',src:q.samples[q.model]}}/>}</details>}
   {!self&&q.kind==='choice'&&<div className={'choices'+(q.pictures||pickShape?' pictures':q.voices?' voiced':'')} role="group" aria-label="选一个答案">
    {q.options?.map((opt,i)=>{
      const selected=chosen===opt
      const correct=!!q.answer&&opt===q.answer
      const wrong=!!q.last&&q.last===opt&&!formDone&&!showExplain
      const pick=<button className={'option'+(selected?' selected':'')+(correct?' right':'')+(wrong?' missed':'')}
        key={opt} onClick={()=>set(opt)} aria-pressed={selected||correct} disabled={busy||formDone||showExplain}
        aria-label={(i+1)+' '+opt} data-value={opt}>
       {pickShape?<Shape index={shapeNames.indexOf(opt)}/>:q.pictures?.[opt]?<Picture name={q.pictures[opt]}/>:<span className="letter">{String.fromCharCode(65+i)}</span>}
       <b lang={q.voices?'en':undefined}>{opt}</b>
       {(selected||correct)&&<CircleCheck className="selected-check" size={20}/>}
       {wrong&&<span className="last-pick">上次选的</span>}
      </button>
      return q.voices?.[opt]?<div className="option-pair" key={opt}>
        {pick}
        <Listen compact clip={{lang:'en',src:q.voices[opt],text:opt}} label={'听 '+String.fromCharCode(65+i)}/>
      </div>:pick
    })}
   </div>}
   {q.kind==='order'&&q.options&&<div className="sorting">
    <div className="chosen-order" aria-live="polite">{q.answer||steps.join(' → ')||(q.pictures?'按听到的顺序点图片':'按顺序点下面的词句')}</div>
    {!formDone&&!showExplain&&<div className="buttons">{q.options.map(v=>
      <button className="soft" key={v} disabled={steps.includes(v)||busy} data-value={v} aria-label={v} onClick={()=>sort([...steps,v])}>{q.pictures?.[v]?<span className="sequence-pic"><Picture name={q.pictures[v]}/><b>{steps.includes(v)?(steps.indexOf(v)+1)+' · ':''}{v}</b></span>:v}</button>)}
      <button className="line" onClick={()=>sort([])}><ListRestart/>重新排</button></div>}
   </div>}
   <form onSubmit={trySubmit} ref={nextEl} className="support">
    {q.kind==='number'&&<label className="number-entry">我的答案
       <input inputMode="numeric" pattern="[0-9]*" maxLength={5} value={q.answer||chosen} onChange={e=>set(e.target.value.replace(/[^\d]/g,''))}
       disabled={!!q.answer||busy} autoComplete="off"/>{q.unit||''}
    </label>}
    {self&&coach}
    {self&&q.selfRate&&!formDone&&<div className="train-check">
      {revealed?.work===q.work?<><p>{revealed.why}</p>
        {revealed.model&&<p>{revealed.model}</p>}
        {revealed.clip&&<Listen clip={revealed.clip} label="听示范"/>}
        <div className="buttons">
          <button className="line" type="button" disabled={busy} onClick={()=>submit('finish','again')}><RefreshCw size={18}/>再练一次</button>
          <button className="primary" type="button" disabled={busy} onClick={()=>submit('finish','pass')}><Check size={18}/>我会了</button>
        </div></>:<button className="primary" type="button" onClick={()=>openSolution(q.work)}><ClipboardCheck size={21}/>完成后核对</button>}
      {showErr&&<Alert msg={showErr}/>}
    </div>}
    {self&&!q.selfRate&&!formDone&&!q.paper&&<div className="selfcheck"><b><ClipboardCheck size={21}/> 自己检查</b><p>{q.why}</p></div>}
    {(formDone||showExplain||assisted||!!q.tries)&&<div role="status" className={'feedback '+(ok?'positive':'')}>
      <Mascot size={63} happy={ok}/>
      <div><b>{ok?(self?'完成啦！':q.result==='independent'?'答对啦！':'这次做对啦！'):showExplain||formDone?'我们一起弄明白':q.level===2?'看看这个例子':q.level===1?'给你一点提示':'再想一想'}</b>
       <p>{showExplain||formDone?q.why:q.hint||'这次还差一点，自己检查一遍吧。'}</p>
       {!!q.revise?.length&&<p className="recheck">先检查第 {q.revise.map(i=>i+1).join('、')} 处。其他答案可以保留。</p>}
       {q.hintSound&&<Listen clip={{src:q.hintSound,lang:q.lesson.startsWith('e')?'en':'zh'}} label={q.skill==='语境选词'?'听句子':q.lesson.startsWith('e')?'听发音':'听词语'}/>}
       {(q.kind==='number'||q.kind==='order')&&!formDone&&q.last&&<small>上次的答案　{q.last}</small>}
      </div>
    </div>}
    {!self&&coach}
    {status&&<div role="status" className="answer-status">{status}</div>}
    {changed&&<div className="answer-status">上次试过这个答案啦，换一个试试。</div>}
    {(showExplain||self)&&!q.selfRate&&!formDone&&<label className="check practice-check"><input type="checkbox" checked={read} onChange={e=>checked(e.target.checked)}/>
      {showExplain?'我看完讲解了，下次再试':q.kind==='speak'?'我已经自己读过了':'我做完了，也检查过了'}</label>}
    {(!q.selfRate||formDone)&&<div className="actions">
     {!quiz&&!self&&!formDone&&!showExplain&&<button className="help" type="button" disabled={busy} onClick={()=>submit('help')}><Lightbulb size={22}/>{q.level>=2?'看讲解':q.level?'看示范':'给我提示'}</button>}
     {formDone?<button className="primary" type="button" onClick={goNext} key="next">{done===all?'看看收获':'下一项'}<ArrowRight/></button>:
       <button className="primary" disabled={busy||((showExplain||self)?!read:!canSend)} type="submit" key="submit">
        {busy?offline?'待保存':'保存中…':quiz?'保存这一题':showExplain||self?'完成这一项':'确定'}<Check size={23}/>
       </button>}
    </div>}
    {!quiz&&!q.level&&!self&&!formDone&&!q.tries&&<label className="check solo"><input type="checkbox" checked={solo} onChange={e=>setSolo(e.target.checked)}/>答错先让我自己改</label>}
   </form>
  </section>}
 </main>
}

