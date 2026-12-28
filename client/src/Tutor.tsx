import {useEffect,useRef,useState,type MouseEvent} from 'react'
import {Camera,ImagePlus,ScanLine,Sparkles,Lightbulb,RotateCw,Undo2,Crop,ShieldCheck,ArrowRight,ChevronRight,NotebookPen} from 'lucide-react'
import {api,identifier} from './api'
import {message,subjects,type Subject,type Mistake,type Start} from './model'
import {Alert,Back,Loading} from './ui'
import {Mascot} from './Art'

type Line={num:string;prompt:string;read:string}
export type Brief={requested?:number;mine?:boolean;lines?:Line[];id:string;kind:string;state:string;version:number;title:string;created:string;model:string;count:number;note:string;point?:string;decision?:string;tip?:string;work?:string;date?:string}
export const kindName:Record<string,string>={audit:'样例抽查',photo:'作业批改',paper:'试卷识别',judge:'动态判题',generate:'智能组题',explain:'错题讲解'}
export const stageName:Record<string,string>={superseded:'已有新作答',waiting:'等待家长确认',working:'正在处理',draft:'待核对',ready:'建议已返回',failed:'需要重试',reviewed:'已核对',published:'已安排'}
type Tip={level:number;tip:string}
type Correction={doc:string;num:string;version:number;prompt:string;body:string;options:string[];read:string;due:string;lesson:string;caption:string;last:string;kind:string;subject:Subject|'';parent?:string;needsReview:boolean;tips:Tip[]}
type Fixed={doc:string;num:string;subject:string;prompt:string;response:string;fixed:string}
export type Desk={epoch:string;variants:{id:string;version:number;num:string;prompt:string;subject:string}[];archive:Fixed[];pending:Brief[];errors:Correction[];text:boolean;enabled:boolean;photos:boolean;remaining:number;day:string}

function canvas(w:number,h:number){
 const c=document.createElement('canvas');c.width=w;c.height=h;return c
}
function jpeg(c:HTMLCanvasElement){
 return new Promise<Blob>((resolve,reject)=>c.toBlob(v=>v?resolve(v):reject(new Error('这张图没有转换成功，请换一张。')),'image/jpeg',.93))
}
type Mode='遮住'|'裁剪'
type Rect={x:number;y:number;w:number;h:number}
export function PhotoPad({kind,epoch,done,existing,version=0,child=false}:{kind:'photo'|'paper';epoch:string;done:(v:Brief)=>void;existing?:string;version?:number;child?:boolean}){
 const [im,show]=useState<HTMLCanvasElement>()
 const [rect,select]=useState<Rect>()
 const [mode,setMode]=useState<Mode>('遮住')
 const [err,error]=useState(''),[busy,setBusy]=useState(false)
 const drag=useRef<{x:number;y:number}|undefined>(undefined)
 const preview=useRef<HTMLCanvasElement>(null)
 const file=useRef<HTMLInputElement>(null),camera=useRef<HTMLInputElement>(null)
 const previous=useRef<HTMLCanvasElement[]>([])
 const nonce=useRef(identifier())
 async function load(blob?:Blob){
  if(!blob)return
  error('');setBusy(true)
  const url=URL.createObjectURL(blob)
  try{
   if(blob.size>32*1024*1024)throw new Error('单张照片请小于 32 MB。')
   const image=new Image();image.src=url;await image.decode()
   const scale=Math.min(1,2400/image.naturalWidth,2800/image.naturalHeight)
   const c=canvas(Math.round(image.naturalWidth*scale),Math.round(image.naturalHeight*scale))
   const ctx=c.getContext('2d')!;ctx.fillStyle='#fff';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(image,0,0,c.width,c.height)
   previous.current=[];nonce.current=identifier();show(c);select(undefined)
  }catch{error('请换一张能打开的照片，建议使用 JPG 或 PNG。')}
  finally{URL.revokeObjectURL(url);setBusy(false)}
 }
 useEffect(()=>{if(existing)api<Blob>('parent/tutor/image/'+existing).then(load).catch(e=>error(message(e)))},[existing,version])
 useEffect(()=>{
  if(!im||!preview.current)return
  const c=preview.current;c.width=im.width;c.height=im.height
  const ctx=c.getContext('2d')!;ctx.drawImage(im,0,0)
  if(rect){ctx.fillStyle=mode==='遮住'?'#243a35':'#17836c44';ctx.fillRect(rect.x,rect.y,rect.w,rect.h);ctx.strokeStyle='#efaa2f';ctx.lineWidth=im.width/250;ctx.strokeRect(rect.x,rect.y,rect.w,rect.h)}
 },[im,rect,mode])
 const pointerAt=useRef(0)
 function point(e:MouseEvent<HTMLCanvasElement>){
  const r=e.currentTarget.getBoundingClientRect()
  return {x:Math.round(Math.max(0,Math.min(1,(e.clientX-r.left)/r.width))*im!.width),y:Math.round(Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))*im!.height)}
 }
 function moveDrag(e:MouseEvent<HTMLCanvasElement>){
  const a=drag.current
  if(!a)return
  const b=point(e)
  select({x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),w:Math.abs(a.x-b.x),h:Math.abs(a.y-b.y)})
 }
 function edit(rotate=false){
  if(!im)return
  let c:HTMLCanvasElement
  if(rotate){
    c=canvas(im.height,im.width)
    const g=c.getContext('2d')!;g.translate(c.width,0);g.rotate(Math.PI/2);g.drawImage(im,0,0)
  }else if(rect){
    const {x,y,w,h}=rect
    if(mode==='裁剪'){
      if(w<40||h<40){error('框选的范围太小啦，请再拉大一点。');return}
      c=canvas(w,h);c.getContext('2d')!.drawImage(im,-x,-y)
    }else{
      c=canvas(im.width,im.height);const g=c.getContext('2d')!
      g.drawImage(im,0,0);g.fillStyle='#243a35';g.fillRect(x,y,w,h)
    }
  }else return
  previous.current=[...previous.current.slice(-3),im];show(c);select(undefined);error('')
 }
 async function upload(){
  if(!im||busy)return
  setBusy(true);error('')
  try{
   const body=await jpeg(im)
   if(body.size>6*1024*1024)throw new Error('这张照片太大了，请裁剪后再试。')
   const query=new URLSearchParams({epoch,kind,nonce:nonce.current,replace:existing||'',version:String(version)})
   const r=await api<Brief>('tutor/photo?'+query,body)
   show(undefined);done(r)
  }catch(e){error(message(e))}finally{setBusy(false)}
 }
 return <div className="photo-pad">
  {!im?<div className="photo-well">
    <div className="photo-plate"><ScanLine size={50}/><Camera size={24}/></div>
    <h2>{existing?'读取原图…':kind==='paper'?'导入一页空白试卷':'拍一页写好的作业'}</h2>
    <p>{child?'拍平、拍清楚，先把名字遮住。':'拍摄或选图后可旋转、裁剪和遮挡。一次处理一页。'}</p>
    {!existing&&<div className="buttons"><button className="primary" disabled={busy} onClick={()=>camera.current?.click()}><Camera/>拍照</button><button className="line" disabled={busy} onClick={()=>file.current?.click()}><ImagePlus/>选择图片</button></div>}
    <input type="file" className="ai-file" accept="image/*" capture="environment" ref={camera} aria-label="拍照上传" onChange={e=>{void load(e.target.files?.[0]);e.target.value=''}}/>
    <input type="file" className="ai-file" accept="image/*" ref={file} aria-label="从文件选择照片" onChange={e=>{void load(e.target.files?.[0]);e.target.value=''}}/>
  </div>:<>
   <div className="ai-tools">{(['遮住','裁剪'] as Mode[]).map(v=><button key={v} aria-pressed={mode===v} onClick={()=>{setMode(v);select(undefined)}}>{v==='遮住'?<ShieldCheck size={18}/>:<Crop size={18}/>}{v}</button>)}
   <button onClick={()=>edit(true)}><RotateCw size={18}/>旋转</button>
   <button disabled={!rect&&!previous.current.length} onClick={()=>{if(rect)select(undefined);else show(previous.current.pop())}}><Undo2 size={18}/>撤销</button></div>
   <p className="ai-sub">{mode==='遮住'?'在姓名、学校等信息上拖一个框，点“确认遮住”。':'拖动选中要保留的题目，点“确认裁剪”。'}</p>
   <canvas ref={preview} aria-label="预览图片，拖动框选区域" onPointerDown={e=>{pointerAt.current=Date.now();e.currentTarget.setPointerCapture(e.pointerId);drag.current=point(e);select(undefined)}}
    onPointerMove={moveDrag}
    onMouseDown={e=>{if(Date.now()-pointerAt.current>650){drag.current=point(e);select(undefined)}}}
    onMouseMove={moveDrag} onMouseUp={()=>drag.current=undefined}
    onMouseLeave={()=>{if(Date.now()-pointerAt.current>650)drag.current=undefined}}
    onPointerCancel={()=>drag.current=undefined} onPointerUp={()=>{pointerAt.current=Date.now();drag.current=undefined}}/>
   <div className="buttons">
    {rect?<button className="primary" onClick={()=>edit()}>确认{mode}</button>:<button className="primary" onClick={upload} disabled={busy}>{busy?'保存中…':existing?'保存图片修改':child?'交给家长看看':'存到家庭主机'}<ArrowRight size={18}/></button>}
    {!existing&&<button className="line" disabled={busy} onClick={()=>show(undefined)}>重选</button>}
   </div></>}
  <Alert msg={err}/>
  <p className="ai-sub"><ShieldCheck size={16}/> 先存到家里的电脑。家长确认后才会发送到云端。</p>
 </div>
}

function useAsk(){
 const [busy,wait]=useState(false),[feedback,reply]=useState(''),[err,error]=useState('')
 const alive=useRef(true)
 useEffect(()=>{alive.current=true;return()=>{alive.current=false}},[])
 async function request(body:object){
  wait(true);error('');reply('')
  try{
   let r=await api<Brief>('tutor/ask',body)
   while(alive.current){
    r=await api<Brief>('tutor/result/'+r.id)
    if(r.state!=='working')break
    await new Promise(ok=>setTimeout(ok,1400))
   }
   if(r.state==='failed'||r.state==='superseded')throw new Error(r.note)
   reply([r.decision,r.point,r.tip].filter(Boolean).join(' · '))
   return !!r.tip
  }catch(e){error(message(e));return false}
  finally{wait(false)}
 }
 return {request,busy,result:<>{busy&&<p className="ai-thinking" role="status">青团正在想办法，你可以先做下一题。</p>}{feedback&&<p className="ai-reply" role="status">{feedback}</p>}<Alert msg={err}/></>}
}

export function MistakeCoach({item,enabled,epoch}:{item:Mistake;enabled:boolean;epoch:string}){
 const [past,set]=useState<Tip[]>([]),[unavailable,notice]=useState('')
 const {request,busy,result}=useAsk()
 const level=item.result?3:item.level
 useEffect(()=>{
  if(!item.hasCoach)return
  let here=true
  api<{history:(Tip&{kind:string;state:string})[]}>('tutor/context/'+item.id).then(r=>{
   if(here)set(r.history.filter(x=>x.kind==='explain'&&x.tip&&x.state==='ready'))
  }).catch(()=>{if(here)notice('之前的提示暂时打不开，稍后再试。')})
  return()=>{here=false}
 },[item.id,item.hasCoach,item.revision])
 if(!level||(!enabled&&!item.hasCoach))return null
 async function ask(){
  try{
   if(await request({epoch,work:item.id,revision:item.revision,mode:'explain',level}))notice('')
  }catch(e){notice(message(e))}
 }
 return <div className="coach-recall">
 {past.length>0&&<details><summary>青团的提示和讲解 · {past.length}</summary>{past.map((h,i)=><p key={i}>{h.tip}</p>)}</details>}
 {enabled&&!past.some(h=>h.level===level)&&<button className="ai-small" disabled={busy} onClick={ask}><Sparkles size={17}/>{level===3?'请青团讲一讲':'换个提示'}</button>}
 {result}{unavailable&&<p role="status">{unavailable}</p>}</div>
}

function CorrectionBox({item,desk,refresh}:{item:Correction;desk:Desk;refresh:()=>void}){
 const [level,set]=useState(1),[value,edit]=useState(''),[msg,note]=useState(''),[saving,save]=useState(false)
 const [checked,done]=useState(false),[justAsked,asked]=useState(false)
 const {request,busy,result}=useAsk()
 const next=Math.max(level,Math.min(3,1+(item.tips.at(-1)?.level||0)))
 const ref={epoch:desk.epoch,id:item.doc,version:item.version,num:item.num}
 async function correct(){
  if(saving)return
  save(true)
  try{
   const r=await api<{ok:boolean;tip:string}>('tutor/fix',{...ref,read:value})
   note(r.tip);done(r.ok);if(r.ok)setTimeout(refresh,1400);else refresh()
  }catch(e){note(message(e));refresh()}finally{save(false)}
 }
 async function check(){
  save(true);note('')
  try{await api('tutor/check-fix',{...ref,read:item.last});refresh()}
  catch(e){note(message(e))}finally{save(false)}
 }
 return <article className="ai-correction">
  <small>{item.subject?subjects[item.subject]+' · '+item.caption:item.kind==='photo'?'纸上作业':'课堂练习'} · 第 {item.num} 题</small>
  <h3>{item.prompt}</h3>{item.body&&<p>{item.body}</p>}{!!item.options?.length&&<p>{item.options.join('　/　')}</p>}
  <p>上次写的是 <b>{item.read}</b></p>
  {item.tips.length>0&&!justAsked&&<details><summary>看之前的提示</summary>{item.tips.map(t=><p key={t.level}>{t.tip}</p>)}</details>}
  {item.last&&<p className="coach-previous">我的订正　{item.last}{item.parent==='再练'&&'　·　家长建议再练一次'}</p>}
  {item.needsReview?<p className="ai-reply" role="status">已请家长看看，先练下一题吧。</p>:
   !checked&&<><label>我再试试<input value={value} disabled={saving} maxLength={500} onChange={e=>{edit(e.target.value);note('')}}/></label>
   <div className="buttons"><button className="primary" disabled={!value.trim()||saving||busy} onClick={correct}>核对订正</button>
   {desk.enabled&&desk.text&&desk.remaining>0&&item.tips.at(-1)?.level!==3&&<button className="soft" disabled={busy||saving} onClick={async()=>{
    if(await request({mode:'explain',epoch:desk.epoch,source:item.doc,num:item.num,level:next})){set(Math.min(3,next+1));asked(true);refresh()}
   }}><Lightbulb size={17}/>{['','给我提示','分步讲','看讲解'][next]}</button>}</div>
   {item.last&&!item.parent&&<button className="ai-small" disabled={saving} onClick={check}>意思一样吗？请家长看看</button>}</>}
  {msg&&<p role="status" className="ai-reply">{msg}</p>}{result}
  {!item.needsReview&&!checked&&<small>{item.due<=desk.day?'今天再看看':'下次复习 '+item.due.slice(5)}</small>}
 </article>
}

function VerifyLine({line,doc,epoch,refresh}:{line:Line;doc:Brief;epoch:string;refresh:()=>void}){
 const [v,put]=useState(line.read),[msg,note]=useState(''),[edit,set]=useState(false)
 return <article className="ai-correction"><b>{line.num}　{line.prompt}</b><p>读到的是　{line.read||'空白'}</p>
 {edit?<><label>写下纸上原来的答案<input maxLength={500} value={v} onChange={e=>put(e.target.value)}/></label>
 <button className="line" disabled={!v.trim()||v.trim()===line.read} onClick={()=>api('tutor/verify',{epoch,id:doc.id,version:doc.version,num:line.num,read:v}).then(()=>{note('已经告诉家长啦！');set(false);refresh()}).catch(e=>note(message(e)))}>请家长再看看</button></>:
 <button className="ai-small" onClick={()=>set(true)}>我写的不是这个</button>}
 {msg&&<p role="status">{msg}</p>}</article>
}

export function ChildTutor({compact=false,learn,subject='all',showAll=false,report}:{compact?:boolean;learn:(x:Start)=>void;subject?:Subject|'all';showAll?:boolean;report?:(count:number)=>void}){
 const [data,set]=useState<Desk>(),[err,error]=useState(''),[msg,note]=useState('')
 function refresh(){api<Desk>('tutor/desk').then(v=>{set(v);error('')}).catch(e=>error(message(e)))}
 useEffect(()=>{refresh();const timer=setInterval(()=>{if(!document.hidden)refresh()},9000);return()=>clearInterval(timer)},[])
 const matches=(r:{subject:string})=>subject==='all'||r.subject===subject
 const visible=(data?.errors||[]).filter(matches)
 const old=showAll?(data?.archive||[]).filter(matches):[]
 const more=(data?.variants||[]).filter(matches)
 const count=visible.length+old.length+more.length
 useEffect(()=>{if(data)report?.(count)},[data,count,report])
 if(!data)return compact?null:err?<Alert msg={err} retry={refresh}/>:<Loading/>
 const fixes=visible.map(r=><CorrectionBox item={r} key={r.doc+r.num} desk={data} refresh={refresh}/>)
 const variants=more.map(v=><div className="ai-list-row" key={v.id+v.num}><div><b>{v.prompt}</b><small>已订正 · 再练一道同类题吧</small></div><button className="line" onClick={()=>api<{task:string}>('tutor/variant',{epoch:data.epoch,id:v.id,version:v.version,num:v.num}).then(learn).catch(e=>error(message(e)))}>换一题</button></div>)
 if(compact)return count?<section className="ai-paper tutor-mistakes"><h2>家长核对的错题{fixes.length?' · '+fixes.length:''}</h2>
  {fixes}{variants}{old.map(t=><details key={t.doc+t.num}><summary>已订正 · {t.prompt}</summary><p>{t.fixed}　{t.response}</p></details>)}<Alert msg={err}/></section>:null
 return <div className="narrow ai-child">
 <Back to="today" label="回到今天"/>
 <div className="ai-banner"><div><small>青团小帮手</small><h1>我的作业夹</h1><p>把写好的作业交给家长，一起找出要练的题。</p></div><Mascot size={97} happy/></div>
 <section className="ai-paper"><PhotoPad epoch={data.epoch} kind="photo" child done={()=>{note('已交给家长，先去做别的练习吧！');refresh()}}/></section>
 {msg&&<p className="ai-reply" role="status">{msg}</p>}<Alert msg={err}/>
 {data.pending.length>0&&<section className="ai-paper"><h2>交出去的作业</h2>{data.pending.map(d=><div key={d.id}><div className="ai-list-row"><NotebookPen size={21}/><div><b>{d.title}</b><small>{d.state==='working'?'青团在看啦':'等家长看看'}</small></div>
 {d.mine&&d.state==='waiting'&&<button className="line" onClick={()=>api('tutor/withdraw',{epoch:data.epoch,id:d.id,version:d.version}).then(refresh).catch(e=>error(message(e)))}>撤回</button>}</div>{!!d.lines?.length&&<details><summary>核对青团读到的字</summary>{d.lines.map(t=><VerifyLine key={t.num} line={t} doc={d} epoch={data.epoch} refresh={refresh}/>)}</details>}</div>)}</section>}
 {variants.length>0&&<section className="ai-paper"><h2>学会了吗？</h2>{variants}</section>}
 {fixes.length>0&&<section className="ai-paper"><h2>再试试 · {fixes.length} 题</h2>{fixes}</section>}
 <a className="train-link" href="#mistakes"><NotebookPen/>去错题本看看<span><ChevronRight/></span></a>
 </div>
}
