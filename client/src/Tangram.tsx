import {useState, useRef,type PointerEvent,type KeyboardEvent} from 'react'
import {RotateCw,FlipHorizontal,Undo2,MoveLeft,MoveUp,MoveDown,MoveRight} from 'lucide-react'
const colors=['#f2ad57','#77be91','#77b7db','#d993be','#f78470','#a49edc','#d3cc68']
// Coordinates in quarter-side units. Together the seven disjoint polygons cover the 4 × 4 square.
const polygons=[
 [[0,0],[4,0],[2,2]],[[0,0],[2,2],[0,4]],[[2,4],[4,4],[4,2]],
 [[1,3],[2,2],[3,3],[2,4]],[[0,4],[1,3],[2,4]],[[2,2],[3,1],[3,3]],[[3,1],[4,0],[4,2],[3,3]]
]
const shapeNames=['大三角形','大三角形','中三角形','正方形','小三角形','小三角形','平行四边形']
const size=50
const original=polygons.map((points,id)=>{
 const center=(d:number)=>points.reduce((s,v)=>s+v[d],0)*size/points.length
 const x=center(0), y=center(1)
 return {id,x:x+110,y:y+45,angle:0,flip:1,
    points:points.map(([a,b])=>(a*size-x)+','+(b*size-y)).join(' ')}
})
type Tile=typeof original[number]
const moves:Record<string,number[]>={ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1],ArrowRight:[1,0]}
export function Tangram({active=0,editable=false}:{active?:number;editable?:boolean}){
 const [pieces,set]=useState(original)
 const [selected,choose]=useState(active-1)
 const drag=useRef<{id:number;dx:number;dy:number;pointer:number}|null>(null)
 const svg=useRef<SVGSVGElement>(null)
 function change(id:number,fn:(p:Tile)=>Partial<Tile>){
   set(prev=>prev.map(p=>{
     if(p.id!==id)return p
     const next={...p,...fn(p)}
     return {...next,x:Math.max(15,Math.min(405,next.x)),y:Math.max(15,Math.min(275,next.y))}
   }))
 }
 function move(dx:number,dy:number){change(selected,p=>({x:p.x+dx*5,y:p.y+dy*5}))}
 function key(e:KeyboardEvent){
   if(!editable)return
   if(e.key in moves){e.preventDefault();const [dx,dy]=moves[e.key];move(dx,dy)}
 }
 function locate(e:PointerEvent){
    const p=svg.current!.createSVGPoint()
    p.x=e.clientX;p.y=e.clientY
    return p.matrixTransform(svg.current!.getScreenCTM()!.inverse())
 }
 function down(p:Tile,e:PointerEvent<SVGGElement>){
   if(!editable||!e.isPrimary)return
   choose(p.id)
   const pos=locate(e)
   drag.current={id:p.id,dx:p.x-pos.x,dy:p.y-pos.y,pointer:e.pointerId}
   svg.current!.setPointerCapture(e.pointerId)
 }
 function dragTo(e:PointerEvent){
   const target=drag.current
   if(!target||e.pointerId!==target.pointer)return
   const {x,y}=locate(e)
   change(target.id,()=>({x:x+target.dx,y:y+target.dy}))
 }
 return <div className={'tangram'+(editable?' playable':'')} onKeyDown={key}>
  <svg viewBox={editable?'0 0 420 290':'103 38 214 214'} ref={svg}
       role="img" aria-label={editable?'七巧板操作区。可选择下方编号，再用移动和旋转按钮。':'1、2 大三角形，3 中三角形，4 正方形，5、6 小三角形，7 平行四边形。'}
       onPointerMove={dragTo} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null}>
   {[...pieces].sort((a,b)=>Number(a.id===selected)-Number(b.id===selected)).map(p=>
    <g key={p.id} transform={'translate('+p.x+' '+p.y+')'} onPointerDown={e=>down(p,e)}>
      <polygon transform={'rotate('+p.angle+') scale('+p.flip+' 1)'} points={p.points}
       fill={colors[p.id]} stroke={selected===p.id?'#0b4f41':'#fffef2'} strokeWidth={selected===p.id?3:1.7} strokeLinejoin="round"/>
      <text y={5} fontSize={16} textAnchor="middle" fontWeight="bold" fill="#192e2a">{p.id+1}</text>
    </g>)}
  </svg>
  {editable&&<>
    <p>点选一块，拖到新位置，或用下方按钮移动。</p>
    <div className="tile-row">{pieces.map(p=><button key={p.id} aria-label={'选择第 '+(p.id+1)+' 块'+shapeNames[p.id]} aria-pressed={selected===p.id}
      onClick={()=>choose(p.id)} style={{background:colors[p.id]}}>{p.id+1}</button>)}</div>
    <div className="buttons">
     {([MoveLeft,MoveUp,MoveDown,MoveRight] as const).map((Icon,i)=>{
      const [dx,dy]=Object.values(moves)[i]
      return <button className="soft move" key={i} aria-label={'向'+'左上下右'[i]+'移'} disabled={selected<0} onClick={()=>move(dx,dy)}><Icon size={21}/></button>
     })}
     <button className="soft" disabled={selected<0} onClick={()=>change(selected,p=>({angle:(p.angle+45)%360}))}><RotateCw size={19}/>旋转</button>
     <button className="soft" disabled={selected<0} onClick={()=>change(selected,p=>({flip:-p.flip}))}><FlipHorizontal size={19}/>翻面</button>
     <button className="line" onClick={()=>{set(original);choose(-1)}}><Undo2 size={18}/>重来</button>
    </div>
  </>}
 </div>
}

