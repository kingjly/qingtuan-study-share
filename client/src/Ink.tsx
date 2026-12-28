import {useEffect,useRef,useState,type PointerEvent} from 'react'
import {Eraser,Undo2,Expand,Shrink,ScanText,Send} from 'lucide-react'
import {api} from './api'
import {message} from './model'
import {target,type Access} from './Voice'

type Point=[number,number]
type InkProps=Access&{put?:(t:string)=>void;allowKeep?:boolean;protected?:boolean;kind?:'zh'|'en'|'math'}
function paint(canvas:HTMLCanvasElement,strokes:Point[][]){
 const g=canvas.getContext('2d')!
 g.clearRect(0,0,canvas.width,canvas.height)
 g.fillStyle=g.strokeStyle='#203f42';g.lineCap='round';g.lineJoin='round';g.lineWidth=7
 for(const line of strokes){
  if(!line.length)continue
  const [p,...rest]=line
  g.beginPath();g.arc(p[0],p[1],3.5,0,Math.PI*2);g.fill()
  g.beginPath();g.moveTo(...p)
  for(const pt of rest)g.lineTo(...pt)
  g.stroke()
 }
}
export function Ink(props:InkProps){
 const canvas=useRef<HTMLCanvasElement>(null),lines=useRef<Point[][]>([]),pointer=useRef<number>(-1)
 const mounted=useRef(true)
 const [wide,expand]=useState(false),[count,change]=useState(0),[note,say]=useState(''),[busy,wait]=useState(false)
 const [confirm,choose]=useState(''),[type,kind]=useState(props.kind||'zh')
 const allowed=props.home.assist?.handwriting&&props.put&&!props.protected
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false}},[])
 function reset(next:Point[][]){
  lines.current=next;change(next.length);paint(canvas.current!,next);choose('');say('')
 }
 function track(e:PointerEvent<HTMLCanvasElement>){
  if(pointer.current!==e.pointerId)return
  const c=e.currentTarget,rect=c.getBoundingClientRect(),line=lines.current.at(-1)!
  const x=(e.clientX-rect.left)*c.width/rect.width,y=(e.clientY-rect.top)*c.height/rect.height
  if(x<0||x>c.width||y<0||y>c.height||line.length>2500)return
  const last=line.at(-1)
  line.push([x,y])
  const g=c.getContext('2d')!
  g.lineCap='round';g.lineWidth=7;g.strokeStyle='#203f42'
  g.beginPath();g.moveTo(...(last??[x-.1,y] as Point));g.lineTo(x,y);g.stroke()
 }
 function start(e:PointerEvent<HTMLCanvasElement>){
  if(busy||e.button!==0||!e.isPrimary||pointer.current!==-1||lines.current.length>=160)return
  e.preventDefault();pointer.current=e.pointerId;e.currentTarget.setPointerCapture(e.pointerId)
  lines.current.push([]);change(lines.current.length);choose('');say('');track(e)
 }
 function finish(e:PointerEvent<HTMLCanvasElement>){
  if(e.pointerId===pointer.current)pointer.current=-1
 }
 async function send(){
  if(!count||busy||!confirm||props.disabled)return
  const save=confirm==='keep'
  const out=document.createElement('canvas')
  const board=canvas.current!
  out.width=960;out.height=Math.round(960*board.clientHeight/Math.max(1,board.clientWidth))||360
  const g=out.getContext('2d')!
  g.fillStyle='#fff';g.fillRect(0,0,960,out.height);g.drawImage(board,0,0,960,out.height)
  wait(true);say(save?'正在交给家长…':'正在看你的笔迹…')
  try{
   const res=await api<{text?:string}>('assist/'+confirm,{...target(props),kind:type,data:out.toDataURL('image/png').split(',')[1],consent:true})
   if(mounted.current){
    if(res.text)props.put?.(res.text)
    say(save?'已放进家长的待核对里。':'对照原稿看一看，写错的字也要留意哦。')
   }
  }catch(e){if(mounted.current)say(message(e))}
  finally{if(mounted.current){wait(false);choose('')}}
 }
 return <div className={'qt-ink'+(wide?' qt-expanded':'')}>
  <div className="qt-row">
   <b>写一写</b>
   <button type="button" disabled={!count||busy} onClick={()=>reset(lines.current.slice(0,-1))}><Undo2/>撤销</button>
   <button type="button" disabled={!count||busy} onClick={()=>reset([])}><Eraser/>重写</button>
   <button type="button" onClick={()=>expand(!wide)}>{wide?<><Shrink/>收起</>:<><Expand/>放大</>}</button>
  </div>
  <div className="qt-canvas">
   {!count&&<span>用手指或笔写在这里</span>}
   <canvas ref={canvas} width="960" height="360" aria-label="手写区" onPointerDown={start} onPointerMove={track}
    onLostPointerCapture={finish} onPointerCancel={finish} onPointerUp={finish} onContextMenu={e=>e.preventDefault()}/>
  </div>
  {props.protected?<small>写好再核对。原笔迹会留在这一题里。</small>:!allowed&&<small>可以当草稿用。识别笔迹需要家长在电脑上开启。</small>}
  <div className="qt-row">
   {allowed&&<><select aria-label="识别内容" value={type} onChange={e=>kind(e.target.value as typeof type)} disabled={busy}>
      <option value="zh">汉字</option><option value="math">数与算式</option><option value="en">英文</option></select>
    <button type="button" disabled={!count||busy||props.disabled} onClick={()=>choose('recognize')}><ScanText/>识别笔迹</button></>}
   {props.allowKeep&&<button type="button" disabled={!count||busy||props.disabled} onClick={()=>choose('keep')}>请家长看看</button>}
  </div>
  {confirm&&<div className="qt-row qt-ask">
   <small>{confirm==='keep'?'这张笔迹只留在家里的电脑，核对后可删除，最多保留 7 天。':'只把这块白板里的笔迹发给 OpenDesign，不要写姓名和学校。'}</small>
   <button type="button" disabled={busy} onClick={()=>choose('')}>取消</button>
   <button type="button" className="qt-yes" disabled={busy||props.disabled} onClick={send}><Send/>{confirm==='keep'?'交给家长':'确认发送笔迹'}</button>
  </div>}
  {note&&<small role="status">{note}</small>}
 </div>
}
