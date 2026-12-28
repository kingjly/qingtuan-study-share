import type {Art} from './model'
import {Tangram} from './Tangram'
import {Diagrams} from './Diagrams'

const seq=(len:number)=>Array.from({length:len},(_,n)=>n)
function Abacus({number}:{number:number}){
 const values=String(number).padStart(3,'0').split('').map(Number)
 return <svg className="abacus" role="img" aria-label={values.map((v,i)=>'百十个'[i]+'位有'+(v>=5?1:0)+'颗上珠和'+(v%5)+'颗下珠靠梁').join('，')} viewBox="0 0 300 230">
  <rect x="12" y="5" width="276" height="192" stroke="#975835" strokeWidth="10" rx="11" fill="#fff5dd"/>
  {values.map((n,i)=><g key={i} transform={'translate('+(i*84+66)+' 0)'}>
    <path d="M0 10v182" stroke="#cb9259" strokeWidth="7"/>
    {[n>=5?57:25,...seq(4).map(k=>k<n%5?90+24*k:106+24*k)].map((y,k)=>
       <ellipse key={k} cx="0" cy={y} rx="32" ry="11.5" fill={(k===0?n>=5:k<=n%5)?'#23896d':'#ce9c6f'} stroke="#653d23" strokeWidth="1.6"/>)}
    <text x="0" y="225" textAnchor="middle" fontSize="17" fill="#3f4d41">{'百十个'[i]}位</text>
  </g>)}
  <rect x="8" y="68" width="284" height="11" rx="3" fill="#704224"/>
 </svg>
}
export default function MathArt({spec:{type,values}}:{spec:Art}){
 const [x,y]=values.map(Number)
 if(type==='tangram'||type==='tangramView')return <Tangram active={x} editable={type==='tangram'}/>
 if(type==='map'){
   const places=x===0?['北','东','南','西']:values.map(String)
   return <div className="direction-chart"><div className="north">↑ 北</div>
     {places.map((v,i)=><div className={'dir dir'+i} key={i}>{v}</div>)}
     <div className="dir middle">{x===0?'我':'座位'}</div>
   </div>
 }
 if(type==='array')return <div className="counter" role="img" aria-label={x+' 行，每行 '+y+' 个圆片'}>{seq(x).map(i=>
   <div className="dot-row" key={i}>{seq(y).map(j=><i key={j}/>)}</div>)}</div>
 if(type==='line'){
   return <div className="numline" aria-label="一步一个数">{seq(y-x+1).map(i=><div key={i}>{x+i}</div>)}</div>
 }
 if(type==='tens'){
   return <div className="bundles" role="img" aria-label={'10 个方框，已放 '+x+' 捆小棒'}>
    {seq(10).map(i=><div key={i}>{i<x&&<span>10</span>}</div>)}
   </div>
 }
 if(type==='digits'){
   const digits=String(values[0])
   return <table className="digits"><thead><tr>{Array.from('万千百十个'.slice(-digits.length)).map(j=><th key={j}>{j}位</th>)}</tr></thead>
    <tbody><tr>{digits.split('').map((v,i)=><td key={i}>{v}</td>)}</tr></tbody></table>
 }
 if(type==='abacus')return <Abacus number={x}/>
 if(type==='vertical'){
   return <div className="sum-board" role="img" aria-label={values.slice(1).join(String(values[0]))+'的竖式'}>
     {values.slice(1).map((v,i)=><div key={i}><span>{i===values.length-2?values[0]:''}</span>{v}</div>)}<b>?</b></div>
 }
 if(type==='price')return <span className="pricetag">{values[0]}　<b>{values[1]} 元 {values[2]} 角</b></span>
 if(type==='coins')return <div className="coins">{seq(x).map(i=><span key={i}>1元</span>)}{seq(y).map(i=><span className="jiao" key={i}>1角</span>)}</div>
 return <Diagrams spec={{type,values}}/>
}

