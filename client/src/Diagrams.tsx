import {useId,useState} from 'react'
import {Check, RotateCcw} from 'lucide-react'
import type {Art} from './model'
import './diagrams.css'

const seq=(n:number)=>Array.from({length:n},(_,i)=>i)
const blue='#2764bb',ink='#244536',red='#cf4731',green='#137554'
const two=(n:number)=>String(n).padStart(2,'0')
function Dial({h,m,s}:{h:number;m:number;s?:number}){
 const sec=s??0
 return <svg viewBox="-112 -112 224 224" className="dial" role="img" aria-label={'短针指在 '+h+' 时的区域，蓝色分针走了 '+m+' 小格'+(s!=null?'，红色秒针走了 '+s+' 小格':'')}>
  <circle r={108} fill="#fffdf8" stroke="#5fb3a2" strokeWidth={7}/>
  <circle r={101} stroke="#e4e5d3" fill="none"/>
  {seq(60).map(i=><path d={i%5?'M0 -98v5':'M0 -98v10'} key={i} transform={'rotate('+i*6+')'} stroke={i%5?'#57736a':ink} strokeWidth={i%5?1.6:3.2} strokeLinecap="round"/>)}
  <path d="M0 7V-51" transform={'rotate('+(30*h+m/2+sec/120)+')'} stroke={ink} strokeLinecap="round" strokeWidth={9}/>
  <path d="M0 11V-88" transform={'rotate('+(6*m+sec/10)+')'} stroke={blue} strokeLinecap="round" strokeWidth={5}/>
  {s!=null&&<path d="M0 17V-97" stroke={red} strokeWidth="2.7" strokeLinecap="round" transform={'rotate('+6*s+')'}/>}
  {seq(12).map(i=><text key={i} x={Math.sin(i*Math.PI/6)*73} y={-Math.cos(i*Math.PI/6)*73+7} fontSize="19" fontWeight={700} textAnchor="middle" fill={ink} stroke="#fffdf8" strokeWidth="2" paintOrder="stroke">{i||12}</text>)}
  <circle r={7} fill="#f5b14e" stroke={ink} strokeWidth={2.5}/>
 </svg>
}
function Clockwork({start}:{start:number}){
 const [t,setTime]=useState(start)
 const h=Math.floor(t/60)||12,m=t%60
 return <section className="clockwork">
  <Dial h={h} m={m}/>
  <output aria-live="polite">{h+':'+two(m)}</output>
  <div className="tool-row">{[-60,-5,-1,1,5,60].map(n=>
    <button type="button" key={n} onClick={()=>setTime((t+n+720)%720)}>{(n>0?'＋':'−')+(Math.abs(n)===60?'1 时':Math.abs(n)+' 分')}</button>)}</div>
  <button type="button" onClick={()=>setTime(start)}><RotateCcw size={17}/>拨回原位</button>
 </section>
}
function Ruler({start,end}:{start:number;end:number}){
 return <div className="measure">
  <svg className="math-svg" viewBox="0 0 394 115" role="img" aria-label={'蓝条从 '+start+' 厘米刻度到 '+end+' 厘米刻度'}>
    <rect x={1} y={44} width={392} height={68} rx={6} fill="#ffedaf" stroke="#ae7327" strokeWidth="2"/>
    {seq(121).map(i=><line key={i} x1={17+i*3} x2={17+i*3} y1={45} y2={i%5?54:i%10?62:76} stroke="#6d4d2c" strokeWidth={i%5?1:1.85}/>)}
    {seq(13).map(i=><text key={i} x={17+i*30} textAnchor="middle" y={99} fontSize="19" fontWeight="600" fill="#573c26">{i}</text>)}
    <rect x={17+30*start} y={7} width={30*(end-start)} height={24} rx={2} fill="#498ac9"/>
    {[start,end].map(v=><line x1={17+30*v} y1={2} x2={17+30*v} y2={77} stroke={red} strokeWidth={2.6} strokeDasharray="5 3" key={v}/>)}
  </svg>
  <small>图上读厘米刻度，量实物要用真尺。</small>
 </div>
}
function Tokens({values}:{values:number[]}){
 const [selected,mark]=useState<number[]>([])
 return <div className="sorter"><div className="tokens">{values.map((n,i)=>{
   const on=selected.includes(i),color=n>=3?'蓝':'红',shape=['圆形','三角形','正方形'][n%3]
   return <button type="button" aria-label={'第 '+(i+1)+' 个，'+color+'色'+shape} key={i} aria-pressed={on} onClick={()=>mark(on?selected.filter(k=>k!==i):[...selected,i])}>
     <svg viewBox="0 0 44 44" aria-hidden="true" fill={n>=3?blue:red}>
      {n%3===0?<circle cx={22} cy={22} r={20}/>:n%3===1?<path d="M22 1 43 41H1Z"/>:<rect x={3} y={3} width={38} height={38}/>}
      <text x={22} y={n%3===1?34:28} fill="white" textAnchor="middle" fontSize={n%3===1?15:17}>{color}</text>
     </svg>
     {on&&<Check size={20} strokeWidth={3.5} aria-hidden="true"/>}
   </button>
 })}</div>
 <div className="tool-row"><output aria-live="polite">{selected.length?'已经标了 '+selected.length+' 个':'点图形做个记号'}</output>
 <button type="button" disabled={!selected.length} onClick={()=>mark([])}>清除记号</button></div></div>
}
export const shapeNames=['正方体','长方体','球','圆柱','正方形','长方形','圆','三角形']
export function Shape({index}:{index:number}){
 const id='ball'+useId().replace(/[^a-zA-Z0-9]/g,'')
 return <svg className="solid-shape" viewBox="0 0 108 102" role="img" aria-label={shapeNames[index]} fill="#acdeda" stroke="#2d6165" strokeLinejoin="round" strokeWidth="2.8">
  {[
   <><path d="M10 27 36 8h62L72 27Z" fill="#dbf2dc"/><path d="M72 27 98 8v62L72 89Z" fill="#70baad"/><rect x={10} y={27} width={62} height={62}/></>,
   <><path d="M6 40 31 22h71L77 40Z" fill="#ffedc7"/><path d="m77 40 25-18v39L77 79Z" fill="#eaa75e"/><rect x={6} y={40} width={71} height={39} fill="#ffcd78"/></>,
   <><defs><radialGradient id={id} cx=".28" cy=".23" r=".76"><stop stopColor="#fff9e7"/><stop offset=".42" stopColor="#ffbea3"/><stop offset="1" stopColor="#d56753"/></radialGradient></defs><circle cx={54} cy={51} r={43} fill={'url(#'+id+')'} stroke="#944b42"/></>,
   <><path d="M22 20v60a32 13 0 0 0 64 0V20" fill="#78bddb"/><path d="M22 80a32 13 0 0 1 64 0" fill="none" strokeDasharray="4 5" strokeWidth="1.4"/><ellipse cx={54} cy={20} rx={32} ry={13} fill="#cee9f4"/></>,
   <rect x={18} y={15} width={72} height={72}/>,<rect x={8} y={26} width={92} height={50} fill="#ffcd78"/>,
   <circle cx={54} cy={51} r={41} fill="#ffbea3" stroke="#944b42"/>,<path d="M54 11 99 88H9Z" fill="#94cde4"/>
  ][index]}
 </svg>
}
function Cuboid({w,d,h}:{w:number;d:number;h:number}){
 // Projection of the exposed faces. All rows have w × d full cells.
 const W=w*34+d*21,H=h*34+d*14
 return <svg className="blocks" viewBox={'-3 -3 '+(W+6)+' '+(H+6)} stroke="#39576d" strokeWidth={1.6} role="img" aria-label={'每排 '+w+' 块，每层 '+d+' 排，叠 '+h+' 层的积木'} strokeLinejoin="round">
  {seq(d).map(k=>seq(w).map(j=><path key={k*w+j} fill="#ffdd96" d={'M'+(k*21+j*34)+' '+((d-k)*14)+'l21-14h34l-21 14Z'}/>))}
  {seq(h).map(r=><g key={r} transform={'translate(0 '+(d*14+r*34)+')'}>
   {seq(w).map(j=><rect key={j} x={j*34} width={34} height={34} fill="#b0e1df"/>)}
   {seq(d).map(k=><path key={'s'+k} fill="#70b0ce" d={'M'+(w*34+k*21)+' '+(-k*14)+'l21-14v34l-21 14Z'}/>)}
  </g>)}
 </svg>
}

export function Diagrams({spec:{type,values}}:{spec:Art}){
 const numbers=values.map(Number)
 const [x,y,z,v]=numbers
 if(type==='clock')return <Dial h={x} m={y} s={z}/>
 if(type==='twoclocks')return <div className="two-dials"><div><Dial h={x} m={y}/>开始</div><div><Dial h={z} m={v}/>结束</div></div>
 if(type==='clockwork')return <Clockwork start={x%12*60+y}/>
 if(type==='ruler')return <Ruler start={x} end={y}/>
 if(type==='segments')return <svg className="math-svg" viewBox="0 0 340 80" role="img" aria-label={'彩带与 '+x+' 个相同的小格对齐'}>
   <rect x="8" y="7" width="324" height="22" fill="#d96253" rx="2"/>
   {seq(x).map(i=><rect key={i} x={8+i*324/x} y="41" width={324/x} height="31" fill={i%2?'#d5edcf':'#98dcc0'} stroke="#2f7759" strokeWidth="1.8"/>)}
   <path d="M8 2v77m324 0V2" stroke="#355545" strokeDasharray="3 3" fill="none"/>
 </svg>
 if(type==='ratio')return <div className="ratio">{['红','蓝'].map((c,i)=>
  <div key={i}>{c}点<div>{seq(i?y:1).map(r=><div className="dot-row" key={r}>{seq(x).map(j=><i style={{background:i?blue:red}} key={j}/>)}</div>)}</div></div>)}</div>
 if(type==='split')return <svg viewBox="0 0 288 102" className="math-svg split" role="img" aria-label={x+' 分成 '+(x-x%10)+' 和 '+x%10+'，分别'+values[2]+y}>
   <path d="M73 61 144 23 215 61" stroke="#6b9485" strokeWidth="2" fill="none"/>
   {[x,x-x%10,x%10].map((n,i)=><g key={i} transform={'translate('+(i===0?144:i===1?73:215)+' '+(i?77:22)+')'}>
    <rect x="-51" y="-20" width="102" height="40" rx="11" fill={i?'#dbf2e8':'#ffedbc'}/>
    <text textAnchor="middle" y="8" fontSize="22" fontWeight="bold" fill={ink}>{i?[n,values[2],y].join(' '):n}</text></g>)}
 </svg>
 if(type==='tokens')return <Tokens values={numbers}/>
 if(type==='chart')return <div className="vote-chart">{numbers.map((n,i)=><div key={i} role="img" aria-label={['画画','唱歌','跳绳'][i]+'涂了 '+n+' 格'}>{['画画','唱歌','跳绳'][i]}
  {seq(9).map(j=><i key={j} style={{background:n>j?[green,blue,red][i]:'#f5f5ed'}}/>)}</div>)}<small>每个涂色格表示 1 人</small></div>
 if(type==='tallies')return <svg className="math-svg tally" viewBox={'0 0 '+Math.ceil(x/5)*56+' 54'} role="img" aria-label={'正字记票，完整的正字有 '+Math.floor(x/5)+' 个，另外有 '+x%5+' 笔'}>
   {seq(x).map(i=><path key={i} transform={'translate('+(Math.floor(i/5)*56)+' 0)'} stroke={ink} d={['M7 8h41','M28 8v38','M28 26h17','M12 23v23','M5 46h46'][i%5]} strokeWidth={3.2} strokeLinecap="round"/>)}
 </svg>
 if(type==='hundreds')return <div className="hundreds" style={{gridTemplateColumns:'repeat('+y/2+',1fr)'}}>{seq(y).map(i=><div key={i}>{i<x?'100':''}</div>)}</div>
 if(type==='range'){
  const pos=34+260*(y-x)/(z-x)
  return <svg viewBox="0 0 328 96" className="math-svg" role="img" aria-label={x+' 和 '+z+' 之间标着 '+y}>
   <path d="M34 36v20m260-20v20M34 46h260" stroke={ink} strokeWidth="3"/>
   <path d={'M34 46H'+pos} stroke={blue} strokeWidth="4"/>
   <circle cx={pos} cy={46} r={6} fill={red} stroke="white" strokeWidth={1.25}/>
   {[x,y,z].map((n,i)=><text key={i} textAnchor="middle" y={i===1?23:82} x={[34,pos,294][i]} fontWeight="bold" fontSize="19" fill={i===1?red:ink}>{n}</text>)}
  </svg>
 }
 if(type==='shapes')return <div className="shape-row">{numbers.map((n,i)=><Shape key={i} index={n}/>)}</div>
 if(type==='cuboid')return <Cuboid w={x} d={y} h={z}/>
 if(type==='squares')return <div className="tile-grid" style={{gridTemplateColumns:'repeat('+x+',minmax(0, 38px))'}}>
  {seq(x*y).map(i=><span style={{background:z&&i>=x*(y-1)?'#ffdf94':'#b5e9da'}} key={i}/>)}</div>
 return null
}

