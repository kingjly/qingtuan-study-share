import {useEffect,useId,useRef,useState,type PointerEvent} from 'react'
import type {CharacterJson} from 'hanzi-writer'
import {ChevronLeft,ChevronRight,Eraser,Eye,EyeOff,Pause,Play,RotateCcw,Undo2} from 'lucide-react'
import {Loading} from './ui'

const transform='translate(0 900) scale(1 -1)'
const frame='-56 -110 1136 1136'

// A blank work area has no access to questions or reference answers. Keep the
// ink in this component so only the child can erase it during the activity.
export function ScratchPad({guide,square=false}:{guide?:string[];square?:boolean}={}){
 const [paths,draw]=useState<string[]>([])
 const [saved,stash]=useState<string[]>([])
 const writing=useRef<{pointer:number;d:string}|null>(null)
 const current=useRef<SVGPathElement>(null)
 function point(e:PointerEvent<SVGSVGElement>){
  const svg=e.currentTarget
  const pair=svg.createSVGPoint()
  pair.x=e.clientX;pair.y=e.clientY
  const {x,y}=pair.matrixTransform(svg.getScreenCTM()!.inverse())
  return Math.round(x)+' '+Math.round(y)
 }
 function down(e:PointerEvent<SVGSVGElement>){
  if(!e.isPrimary||e.button!==0||writing.current)return
  e.currentTarget.setPointerCapture(e.pointerId)
  writing.current={pointer:e.pointerId,d:'M '+point(e)+' l .01 0'}
  current.current?.setAttribute('d',writing.current.d)
 }
 function move(e:PointerEvent<SVGSVGElement>){
  const stroke=writing.current
  if(!stroke||stroke.pointer!==e.pointerId)return
  stroke.d+=' L '+point(e)
  current.current?.setAttribute('d',stroke.d)
 }
 function finish(e:PointerEvent<SVGSVGElement>){
  const stroke=writing.current
  if(!stroke||stroke.pointer!==e.pointerId)return
  writing.current=null
  current.current?.removeAttribute('d')
  draw(prev=>[...prev,stroke.d]);stash([])
 }
 return <div className={'tb-ink'+(square?' tb-square':'')}>
  <div className={square?'tian':'tb-paper'}>
   <svg role="img" aria-label={square?'自己写字的田字格':'空白草稿纸'} viewBox={square?frame:'0 0 800 440'}
    onPointerDown={down} onPointerMove={move} onPointerUp={finish}
    onPointerCancel={finish} onLostPointerCapture={finish}>
    {guide&&<g transform={transform} fill="#d8ddd4">{guide.map((d,i)=><path key={i} d={d}/>)}</g>}
    <g stroke="#26483e" fill="none" strokeWidth={square?36:6} strokeLinecap="round" strokeLinejoin="round">
     {paths.map((d,i)=><path key={i} d={d}/>)}<path ref={current}/>
    </g>
   </svg>
  </div>
  <div className="tb-ink-actions">
   <button type="button" disabled={!paths.length&&!saved.length} onClick={()=>{
    if(!paths.length){draw(saved);stash([])}else{draw(paths.slice(0,-1));stash([])}
   }}><Undo2 size={18}/>{!paths.length&&saved.length?'恢复':'撤一笔'}</button>
   <button type="button" disabled={!paths.length} onClick={()=>{stash(paths);draw([])}}><Eraser size={18}/>清空</button>
  </div>
 </div>
}

export function StrokeGuide({ch}:{ch:string}){
 const [glyph,load]=useState<CharacterJson>()
 const [failed,fail]=useState(false)
 const [trace,setTrace]=useState(true)
 const [hidden,hide]=useState(false)
 useEffect(()=>{
  const controller=new AbortController()
  fail(false);load(undefined)
  fetch('/strokes/'+ch.codePointAt(0)+'.json',{signal:controller.signal}).then(r=>{
   if(!r.ok)throw new Error()
   return r.json() as Promise<CharacterJson>
  }).then(data=>{
   if(controller.signal.aborted)return
   if(data.strokes?.length&&data.medians?.length===data.strokes.length)load(data)
   else fail(true)
  }).catch(()=>{if(!controller.signal.aborted)fail(true)})
  return ()=>controller.abort()
 },[ch])
 if(failed)return <p className="muted">这个字的笔顺暂时打不开，请先看看课本。</p>
 if(!glyph)return <Loading/>
 return <div className="tb-trace">
  <div>
   {hidden?<div className="tian tb-hidden"><EyeOff size={26}/>试试自己写</div>:<PlayStrokes glyph={glyph} ch={ch}/>}
   <button type="button" className="tb-quiet" aria-pressed={hidden} onClick={()=>hide(!hidden)}>
    {hidden?<Eye size={17}/>:<EyeOff size={17}/>}{hidden?'打开范字':'藏起范字'}
   </button>
  </div>
  <div><ScratchPad square guide={!hidden&&trace?glyph.strokes:undefined}/>
   <label className="check"><input type="checkbox" disabled={hidden} checked={!hidden&&trace}
    onChange={e=>setTrace(e.target.checked)}/>描红</label>
  </div>
 </div>
}

function PlayStrokes({glyph,ch}:{glyph:CharacterJson;ch:string}){
 const n=glyph.strokes.length
 const [step,seek]=useState(n)
 const [playing,play]=useState(false)
 const clip=useId().replace(/[^\w-]/g,'')+'-tb'
 // The median path is clipped to the real stroke, preserving stroke direction
 // and the exact final shape. Fractional steps allow pause and resume midway.
 useEffect(()=>{
  if(!playing||step>=n)return
  let tick=0,start=performance.now()
  const cursor=step
  function run(t:number){
   const value=Math.min(n,cursor+(t-start)/980)
   seek(value)
   if(value<n)tick=requestAnimationFrame(run)
   else play(false)
  }
  tick=requestAnimationFrame(run)
  return ()=>cancelAnimationFrame(tick)
 },[playing,n])
 const index=Math.floor(step),progress=Math.min(1,(step-index)*1.3)
 function jump(pos:number){play(false);seek(Math.max(0,Math.min(n,pos)))}
 return <>
  <div className="tian">
   <svg viewBox={frame} role="img" aria-label={ch+'的笔顺，共 '+n+' 画'}>
    <g transform={transform}>
     {glyph.strokes.map((d,i)=><path d={d} key={i}
       fill={i>=index?'#eaded0':!playing&&i===index-1&&step<n?'#b84c2d':'#23483d'}/>)}
     {index<n&&progress>0&&<>
       <clipPath id={clip}><path d={glyph.strokes[index]}/></clipPath>
       <polyline clipPath={'url(#'+clip+')'} points={glyph.medians[index].map(p=>p.join(',')).join(' ')}
         pathLength={1} fill="none" stroke="#b84c2d" strokeWidth={180} strokeLinecap="round"
         strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1-progress}/>
     </>}
    </g>
   </svg>
  </div>
  <div className="tb-step">
   <button type="button" disabled={!step} aria-label="上一笔" onClick={()=>jump(Math.ceil(step)-1)}><ChevronLeft/></button>
   <b>{Math.ceil(step)} / {n}</b>
   <button type="button" disabled={step>=n} aria-label="下一笔" onClick={()=>jump(Math.floor(step)+1)}><ChevronRight/></button>
  </div>
  <div className="tb-step">
   <button type="button" onClick={()=>jump(0)} aria-label="回到起笔"><RotateCcw size={17}/></button>
   <button type="button" className="tb-play" onClick={()=>{if(step===n)seek(0);play(!playing)}}>
    {playing?<Pause size={17}/>:<Play size={17}/>}{playing?'暂停':step===n||!step?'看笔顺':'继续'}
   </button>
  </div>
 </>
}
