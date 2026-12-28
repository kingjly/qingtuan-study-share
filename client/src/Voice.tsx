import {useEffect,useRef,useState,type PointerEvent} from 'react'
import {Mic,Square,Trash2,Volume2,Send} from 'lucide-react'
import {api} from './api'
import {message,type Home,type Question} from './model'
import './assist.css'

export type Access={home:Home;q?:Question;disabled?:boolean}
export function target({home,q}:Access){return {epoch:home.epoch,work:q?.work||'',revision:q?.revision||0}}
export type Language='zh'|'en'
export function audioLanguage(t:string):Language{
 return /[\u4e00-\u9fff]/.test(t)?'zh':'en'
}
let stopActive:(()=>void)|undefined
export function quiet(){
 stopActive?.()
 document.querySelectorAll('audio').forEach(a=>{if(!a.paused)a.pause()})
}
export function useReader(){
 const [reading,show]=useState(false),[note,tell]=useState('')
 const seq=useRef(0),audio=useRef<HTMLAudioElement|null>(null)
 function stop(){
  seq.current++
  if(audio.current){audio.current.pause();audio.current=null}
  if(stopActive===stop){stopActive=undefined;window.speechSynthesis?.cancel()}
  show(false)
 }
 const latest=useRef(stop)
 // Use one stable owner for playback, including after a component rerenders.
 const exit=latest.current
 useEffect(()=>{
  const lose=()=>{if(document.hidden)exit()}
  document.addEventListener('visibilitychange',lose)
  window.addEventListener('qt:clip',exit)
  window.speechSynthesis?.getVoices()
  return()=>{exit();document.removeEventListener('visibilitychange',lose);window.removeEventListener('qt:clip',exit)}
 },[])
 function play(text:string,src='',lang=audioLanguage(text)){
  quiet();exit();stopActive=exit
  const n=seq.current
  show(true);tell('')
  const done=()=>{if(n===seq.current){show(false);stopActive=undefined}}
  const fail=()=>{if(n===seq.current){tell(src?'声音已备好。点一下“再听一遍”播放。':'缺少设备朗读声音，可以先看文字。');done()}}
  if(src){
   const a=new Audio(src);audio.current=a
   a.onended=done;a.onerror=fail;void a.play().catch(fail)
  }else{
   const synth=window.speechSynthesis
   const voice=synth?.getVoices().find(v=>v.localService&&(lang==='zh'?/^(zh[-_]CN|cmn|zh[-_]Hans)/i:/^en[-_]/i).test(v.lang))
   if(!voice){fail();return}
   const chunks=text.match(/[^。！？!?；\n]+[。！？!?；\n]?/g)||[text]
   const next=()=>{
    if(n!==seq.current)return
    const sentence=chunks.shift()
    if(!sentence){done();return}
    const u=new SpeechSynthesisUtterance(sentence)
    u.voice=voice;u.lang=voice.lang;u.rate=.86;u.onend=next;u.onerror=fail
    synth.speak(u)
   }
   next()
  }
 }
 return {reading,stop:exit,play,note}
}

// Browser audio is converted in memory. Only the child-confirmed PCM clip can be uploaded.
function wave(chunks:Float32Array[],rate:number){
 const samples=new Float32Array(chunks.reduce((n,v)=>n+v.length,0))
 let at=0
 for(const v of chunks){samples.set(v,at);at+=v.length}
 const ratio=rate/16000,n=Math.min(192000,Math.floor(samples.length/ratio))
 if(n<4800)throw Error('声音太短啦，请按住说完一句话。')
 const out=new ArrayBuffer(44+n*2),v=new DataView(out)
 function chars(i:number,s:string){for(const c of s)v.setUint8(i++,c.charCodeAt(0))}
 chars(0,'RIFF');v.setUint32(4,n*2+36,true);chars(8,'WAVEfmt ');v.setUint32(16,16,true)
 v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,16000,true);v.setUint32(28,32000,true)
 v.setUint16(32,2,true);v.setUint16(34,16,true);chars(36,'data');v.setUint32(40,n*2,true)
 let power=0
 for(let i=0;i<n;i++){
  const start=Math.floor(i*ratio),end=Math.max(start+1,Math.floor((i+1)*ratio))
  let s=0
  for(let j=start;j<end;j++)s+=samples[j]
  const value=Math.min(1,Math.max(-1,s/(end-start)))
  power+=value*value;v.setInt16(44+i*2,value*32767,true)
 }
 if(power/n<0.000004)throw Error('没有听清声音，再试一次吧。')
 return new Blob([out],{type:'audio/wav'})
}
async function encoded(blob:Blob){
 const bytes=new Uint8Array(await blob.arrayBuffer())
 let text=''
 for(let i=0;i<bytes.length;i+=8192)text+=String.fromCharCode(...bytes.subarray(i,i+8192))
 return btoa(text)
}
type Recording={id:number;release:()=>void;chunks:Float32Array[];rate:number;timer?:number;counter?:number}
export function Microphone(props:Access&{lang:Language;put:(t:string)=>void;onStart?:()=>void}){
 const [preview,stage]=useState<{url:string;blob:Blob}>(),[busy,wait]=useState(false)
 const [info,say]=useState(''),[time,tick]=useState(-1)
 const rec=useRef<Recording|null>(null),alive=useRef(true)
 const allowed=!!props.home.assist?.transcribe
 const secure=window.isSecureContext&&!!navigator.mediaDevices?.getUserMedia
 const ref=target(props)
 function end(cancel:boolean){
  const r=rec.current
  if(!r)return
  rec.current=null
  clearTimeout(r.timer);clearInterval(r.counter)
  r.release();tick(-1)
  if(cancel){say('录音已取消。');return}
  try{
   const blob=wave(r.chunks,r.rate)
   stage({blob,url:URL.createObjectURL(blob)});say('')
  }catch(e){say(message(e))}
 }
 useEffect(()=>()=>{if(preview)URL.revokeObjectURL(preview.url)},[preview])
 useEffect(()=>{
  alive.current=true
  const cancel=()=>end(true),hide=()=>{if(document.hidden)cancel()}
  window.addEventListener('pagehide',cancel);document.addEventListener('visibilitychange',hide)
  return()=>{alive.current=false;cancel();window.removeEventListener('pagehide',cancel);document.removeEventListener('visibilitychange',hide)}
 },[])
 useEffect(()=>{if(!allowed||props.disabled)end(true)},[allowed,props.disabled])
 async function begin(id:number){
  if(rec.current||!secure||!allowed||busy||props.disabled)return
  props.onStart?.();quiet();stage(undefined);say('请允许使用麦克风，看到计时再开始说。')
  const r:Recording={id,release:()=>{},chunks:[],rate:48000}
  rec.current=r
  try{
   const ctx=new AudioContext()
   r.release=()=>{void ctx.close()}
   void ctx.resume().catch(()=>{})
   const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true},video:false})
   const close=()=>stream.getTracks().forEach(t=>t.stop())
   if(rec.current!==r){close();return}
   r.release=()=>{close();void ctx.close()}
   const source=ctx.createMediaStreamSource(stream)
   const node=ctx.createScriptProcessor(2048,1,1)
   r.rate=ctx.sampleRate
   node.onaudioprocess=e=>{if(rec.current===r&&r.chunks.length<12*r.rate/2048+1)r.chunks.push(e.inputBuffer.getChannelData(0).slice())}
   source.connect(node);node.connect(ctx.destination)
   r.release=()=>{node.onaudioprocess=null;source.disconnect();node.disconnect();close();void ctx.close()}
   tick(0);say('')
   r.counter=window.setInterval(()=>tick(n=>n+1),1000)
   r.timer=window.setTimeout(()=>end(false),12000)
  }catch(e){if(rec.current===r){
   end(true)
   const reason=e instanceof DOMException&&e.name==='NotAllowedError'?'请允许访问，或用键盘听写。':e instanceof TypeError?'请换一个支持录音的浏览器。':'可以用键盘上的话筒，或直接打字。'
   say('没能打开麦克风。'+reason)
  }}
 }
 function inside(e:PointerEvent<HTMLButtonElement>){
  const r=e.currentTarget.getBoundingClientRect()
  return e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom
 }
 async function confirm(){
  if(!preview||busy||!allowed)return
  wait(true);say('正在听这句话…')
  try{
   const r=await api<{text:string}>('assist/transcribe',{...ref,data:await encoded(preview.blob),consent:true,lang:props.lang})
   if(alive.current){stage(undefined);props.put(r.text);say('先看看听对了没有，可以改字。')}
  }catch(e){if(alive.current)say(message(e))}
  finally{if(alive.current)wait(false)}
 }
 if(!secure||!allowed)return <small className="qt-note">{!secure?'这里可用键盘上的话筒。网页录音请使用家庭安全入口。':'点键盘上的话筒也能说。网页录音需要家长开启。'}</small>
 return <div className="qt-mic">
  <button className={'qt-hold'+(time>=0?' is-hot':'')} type="button" disabled={busy||props.disabled}
   onContextMenu={e=>e.preventDefault()} onPointerDown={e=>{if(e.isPrimary&&e.button===0){e.currentTarget.setPointerCapture(e.pointerId);void begin(e.pointerId)}}}
   onPointerMove={e=>{if(rec.current?.id===e.pointerId&&!inside(e))end(true)}}
   onPointerUp={e=>{if(rec.current?.id===e.pointerId)end(!inside(e))}}
   onPointerCancel={()=>end(true)} onLostPointerCapture={e=>{if(rec.current?.id===e.pointerId)end(true)}}
   onKeyDown={e=>{if(e.key==='Escape')end(true);if(e.key===' '||e.key==='Enter'){e.preventDefault();if(!e.repeat)void begin(-1)}}}
   onKeyUp={e=>{if(e.key===' '||e.key==='Enter')end(false)}} onBlur={()=>{if(rec.current?.id===-1)end(true)}}>
   <Mic size={19}/>{time>=0?'正在听 '+time+' 秒 · 滑出取消':preview?'按住重说':'按住说话'}</button>
  {preview&&<div className="qt-clip">
   <audio controls src={preview.url} aria-label="试听这段录音"/>
   <div className="qt-row"><button type="button" onClick={()=>{stage(undefined);say('')}} disabled={busy}><Trash2/>丢弃</button>
    <button type="button" className="qt-yes" disabled={busy||props.disabled} onClick={confirm}><Send/>确认发送录音转文字</button></div>
   <small>仅发送这段录音到 OpenDesign。核对文字后才会答题。</small>
  </div>}
  {info&&<small role="status">{info}</small>}
 </div>
}
export function Reader({text,src,label='听一听'}:{text:string;src?:string;label?:string}){
 const r=useReader()
 return <><button type="button" onClick={()=>r.reading?r.stop():r.play(text,src)}>
  {r.reading?<><Square/>停止</>:<><Volume2/>{label}</>}</button>{r.note&&<small>{r.note}</small>}</>
}
