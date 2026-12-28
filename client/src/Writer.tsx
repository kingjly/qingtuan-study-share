import { useEffect,useState,useRef,type PointerEvent } from 'react'
import HanziWriter, {type CharacterJson} from 'hanzi-writer'
import {Eraser,Play,Undo2} from 'lucide-react'

export default function Writer({chars}:{chars:string[]}){
 const [ch,set]=useState(chars[0])
 const sample=useRef<HTMLDivElement>(null)
 const writer=useRef<HanziWriter|null>(null)
 const [ink,setInk]=useState<string[]>([])
 const [fail,warn]=useState(false)
 const [tracing,trace]=useState(true)
 const pointer=useRef<number|null>(null)
 const [json,load]=useState<CharacterJson|null>(null)
 const [playing,lock]=useState(false)
 useEffect(()=>{
  let active=true
  load(null);warn(false);setInk([]);lock(false)
  pointer.current=null
  const el=sample.current!
  fetch('/strokes/'+ch.codePointAt(0)+'.json').then(r=>r.json()).then((data:CharacterJson)=>{
   if(!active)return
   load(data)
   writer.current=HanziWriter.create(el,ch,{
     charDataLoader:()=>data,width:200,height:200,padding:15,strokeColor:'#24473f',outlineColor:'#d9e7d8',
     delayBetweenStrokes:360,strokeAnimationSpeed:.86,showOutline:true,showCharacter:true
   })
   el.querySelector('svg')?.setAttribute('viewBox','0 0 200 200')
  }).catch(()=>{if(active)warn(true)})
  return ()=>{active=false;writer.current=null;el.replaceChildren()}
 },[ch])
 function point(e:PointerEvent<SVGSVGElement>){
   const b=e.currentTarget.getBoundingClientRect()
   return Math.round((e.clientX-b.left)*200/b.width)+' '+Math.round((e.clientY-b.top)*200/b.height)
 }
 function down(e:PointerEvent<SVGSVGElement>){
  if(!e.isPrimary||e.button!==0)return
  pointer.current=e.pointerId
  e.currentTarget.setPointerCapture(e.pointerId)
  const pos=point(e)
  setInk(prev=>[...prev,'M '+pos+' l .01 0'])
 }
 function move(e:PointerEvent<SVGSVGElement>){
   if(pointer.current!==e.pointerId)return
   const s=point(e)
   setInk(prev=>prev.length?[...prev.slice(0,-1),prev[prev.length-1]+' L '+s]:prev)
 }
 async function show(){
  const current=writer.current
  if(!current)return
  lock(true)
  try{await current.animateCharacter()}finally{if(writer.current===current)lock(false)}
 }
 return <section className="writing">
   <div className="buttons">{chars.map(c=><button key={c} className="choose-char" onClick={()=>set(c)} aria-pressed={c===ch}>{c}</button>)}</div>
   <div className="tians">
    <div><div ref={sample} className="tian" role="img" aria-label={ch+'的写法'}/><b>看范字</b></div>
    <div><div className="tian"><svg viewBox="0 0 200 200" role="img" aria-label={ch+'的描写格，也可以写在纸上'}
     onPointerDown={down} onPointerMove={move} onPointerCancel={()=>pointer.current=null} onPointerUp={()=>pointer.current=null}
     style={{width:'100%',height:'100%',touchAction:'none',userSelect:'none'}}>
     {tracing&&json&&<g transform="translate(15 163.75) scale(.166015625 -.166015625)" fill="#e0e4d9">{json.strokes.map((d,i)=><path d={d} key={i}/>)}</g>}
     {ink.map((d,i)=><path d={d} key={i} fill="none" stroke="#173d33" strokeWidth="6.7" strokeLinecap="round" strokeLinejoin="round"/>)}
    </svg></div><b>自己写</b></div>
   </div>
   <div className="buttons"><button className="soft" disabled={!json||playing} onClick={show}><Play size={19}/>{playing?'演示中':'看笔顺'}</button>
    <button className="line" onClick={()=>setInk(ink.slice(0,-1))} disabled={!ink.length}><Undo2 size={17}/>撤一笔</button>
    <button className="line" onClick={()=>setInk([])} disabled={!ink.length}><Eraser size={17}/>清空</button>
    <label className="check"><input type="checkbox" checked={tracing} onChange={e=>trace(e.target.checked)}/>描红</label>
   </div>
   <p className="muted">{fail?'范字暂时打不开，请翻到课本。':'切换字会擦掉练习。字形和笔顺请以课本为准。'}</p>
 </section>
}

export function FirstStrokes({ch}:{ch:string}){
 const [paths,draw]=useState<string[]>()
 const [err,fail]=useState(false)
 useEffect(()=>{
  let current=true
  fetch('/strokes/'+ch.codePointAt(0)+'.json').then(r=>r.json()).then((d:CharacterJson)=>{
   if(current)draw(d.strokes)
  }).catch(()=>{if(current)fail(true)})
  return ()=>{current=false}
 },[ch])
 if(err)return <span>先听词语，等连上电脑再看起笔。</span>
 if(!paths)return <span>正在打开田字格…</span>
 const visible=Math.max(1,Math.ceil(paths.length*.46))
 return <div className="stroke-clue">
   <div className="tian"><svg viewBox="-45 -100 1114 1114" role="img" aria-label={'前 '+visible+' 笔'}>
    <g transform="translate(0 900) scale(1 -1)" fill="#275344">
     {paths.slice(0,visible).map((d,i)=><path d={d} key={i}/>)}
    </g>
   </svg></div>
   <div>这个字有 {paths.length} 笔<br/>先看前 {visible} 笔</div>
 </div>
}

