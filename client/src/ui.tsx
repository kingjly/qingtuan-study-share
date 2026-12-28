import { useEffect,useRef,useState, type ReactNode } from 'react'
import {ArrowLeft, CircleAlert, RefreshCw, Volume2, Pause, Check} from 'lucide-react'
import { type Clip,go } from './model'

export function Back({to,label='返回'}:{to:string;label?:string}){
 return <a className="back" href={'#'+to}><ArrowLeft size={20}/>{label}</a>
}
export function Alert({msg,retry}:{msg:string;retry?:()=>void}){
 if(!msg)return null
 return <div className="alert" role="alert"><CircleAlert size={20}/><span>{msg}</span>
   {retry&&<button onClick={retry} className="line"><RefreshCw size={17}/>重试</button>}</div>
}
export function Loading(){return <div className="loading" role="status">正在打开…</div>}
export function Meter({done,total}:{done:number;total:number}){
 return <div className="meter" role="progressbar" aria-label="完成进度" aria-valuenow={done} aria-valuemax={total} aria-valuemin={0}><i style={{width:(total?Math.min(100,100*done/total):0)+'%'}}/></div>
}
export function Empty({title,children,action='去选一课',to='explore'}:{title:string;children:ReactNode;action?:string;to?:string}){
 return <section className="empty"><img src="/leaf.svg" alt="" width="78"/><h2>{title}</h2><p>{children}</p>
 {action&&<button className="primary" onClick={()=>go(to)}>{action}</button>}</section>
}
let current:HTMLAudioElement|undefined
export function Listen({clip,label='听一听',onEnd,compact=false}:{clip:Clip;label?:string;onEnd?:()=>void;compact?:boolean}){
 const a=useRef<HTMLAudioElement|null>(null)
 const [state,set]=useState<'new'|'play'|'heard'|'paused'|'error'>('new')
 const [slow,setSlow]=useState(false)
 useEffect(()=>{const player=a.current;return ()=>{if(player){player.pause();if(current===player)current=undefined}}},[clip.src])
 async function play(){
   if(!a.current)return
   if(state==='play'){a.current.pause();return}
   window.dispatchEvent(new Event('qt:clip'))
   if(current&&current!==a.current)current.pause()
   const audio=current=a.current
   if(state==='error')audio.load()
   audio.playbackRate=slow?0.78:1
   // A finished media element restarts on play(). Seeking to zero while play()
   // is pending can pause the native player in WebKit.
   try{await audio.play()}catch(e){if((e as Error).name!=='AbortError')set('error')}
 }
 return <span className={'listen '+(compact?'compact':'')+(state==='play'?' playing':'')}>
  <audio ref={a} src={clip.src} preload="none" onPlay={()=>set('play')} onPause={()=>set(s=>s==='play'?'paused':s)}
     onEnded={()=>{set('heard');onEnd?.()}} onError={()=>set('error')}/>
  <button type="button" className="audio-btn" onClick={play} aria-label={state==='play'?'暂停':label+(clip.text?' '+clip.text:'')}>
    {state==='play'?<Pause/>:<Volume2/>}
    <span>{state==='play'?'暂停':state==='error'?'重新播放':state==='heard'?'再听一次':state==='paused'?'继续播放':label}</span>
    {state==='heard'&&<Check size={18}/>}
  </button>
  {!compact&&<button type="button" className="speed" aria-label="慢速播放" aria-pressed={slow} onClick={()=>{
     setSlow(!slow);if(a.current)a.current.playbackRate=!slow?0.78:1
  }}>{slow?'慢速中':'慢一点'}</button>}
  {state==='error'&&<small role="alert">声音没播出来，请检查主机连接再试。</small>}
 </span>
}

