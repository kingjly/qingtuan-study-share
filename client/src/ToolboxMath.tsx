import {useState} from 'react'
import {ArrowLeftRight,Clock3,Compass,Grid3X3,Minus,Plus,Puzzle,RotateCcw,Ruler,SquarePen,Wallet} from 'lucide-react'
import {Diagrams} from './Diagrams'
import {Tangram} from './Tangram'
import {ScratchPad} from './ToolboxInk'

const ns=Array.from({length:9},(_,i)=>i+1)
const digit='零一二三四五六七八九'
function chant(a:number,b:number){
 const p=a*b,t=Math.floor(p/10),u=p%10
 return digit[Math.min(a,b)]+digit[Math.max(a,b)]+(t===0?'得'+digit[u]:(p===10?'一':t===1?'':digit[t])+'十'+(u?digit[u]:''))
}
type Example={a:number;b:number;op:string}
export function mathSample(s:string):Example|undefined{
 const raw=s.normalize('NFKC').replace(/\s+/g,'').replace(/等于|[=?]+$/g,'')
   .replace(/乘以?/,'×').replace(/除以/,'÷').replace('加','+').replace('减','-')
 const m=raw.match(/^(\d{1,2})([÷/×xX*+−-])(\d{1,2})$/)
 if(!m)return
 const a=Number(m[1]),b=Number(m[3])
 if(/[+−-]/.test(m[2]))return {a,b,op:m[2]==='+'?'+':'-'}
 if(!b||b>9||!a)return
 if(/[÷/]/.test(m[2]))return a%b===0&&a/b<=9?{a:a/b,b,op:'÷'}:undefined
 return a<=9?{a,b,op:'×'}:undefined
}
function Dots({example}:{example?:Example}){
 const [a,row]=useState(example?.a??6),[b,col]=useState(example?.b??7)
 const [mode,change]=useState(example?.op==='÷'?2:0),[chosen,mark]=useState<number[]>([])
 const [show,reveal]=useState(false)
 const sum=a*b
 function init(x:number,y:number){row(x);col(y);mark([]);reveal(false)}
 const formula=mode===2?[sum,'÷',b,'＝',a]:[a,'×',b,'＝',sum]
 return <div className="tb-dot-board">
  <div className="tb-settings">
   <h2>摆一摆，数一数</h2>
   {['摆几行','每行几个'].map((t,i)=><div key={t}>
    <b>{t}</b>
    <div className="tb-factor" role="group" aria-label={t}>{ns.map(n=>
      <button type="button" key={n} aria-pressed={n===(i?b:a)} onClick={()=>i?init(a,n):init(n,b)}>{n}</button>)}</div>
   </div>)}
   <button className="tb-quiet" type="button" onClick={()=>init(b,a)}><ArrowLeftRight size={18}/>把行和列换一换</button>
   <div className="tb-toggle">{['求积','填因数','求商'].map((s,i)=>
    <button type="button" aria-pressed={mode===i} key={s} onClick={()=>{change(i);reveal(false)}}>{s}</button>)}</div>
  </div>
  <div className="tb-array">
   <div className="tb-dots" role="group" aria-label={a+' 行，每行 '+b+' 个'}>
    {ns.slice(0,a).map(i=><button type="button" aria-label={'圈第 '+i+' 行'} key={i} aria-pressed={chosen.includes(i)}
      onClick={()=>mark(chosen.includes(i)?chosen.filter(n=>n!==i):[...chosen,i])}>
     {ns.slice(0,b).map(j=><i key={j}/>)}
    </button>)}
   </div>
   <p className="muted">{chosen.length?'圈了 '+chosen.length+' 行，每行 '+b+' 个。':'点一行小圆点，把这一行圈起来。'}</p>
   <div className="tb-formula">{formula.map((s,i)=>i===(mode===1?0:4)
     ?<b key={i}>{show?s:'？'}</b>:<span key={i}>{s}</span>)}</div>
   <button className="tb-quiet" type="button" aria-expanded={show} onClick={()=>reveal(!show)}>{show?'再想一次':'看口诀'}</button>
   {show&&<div className="tb-chanted" aria-live="polite"><strong>{chant(a,b)}</strong>
    <p>{sum} ÷ {a} ＝ {b}　{sum} ÷ {b} ＝ {a}</p></div>}
  </div>
  <details><summary>全部 45 条口诀</summary>
   <div className="tb-times">{ns.flatMap(j=>ns.slice(0,j).map(i=>
    <button type="button" key={i+'x'+j} aria-pressed={a===i&&b===j}
     onClick={ev=>{init(i,j);change(0);ev.currentTarget.closest('.tb-dot-board')?.querySelector('.tb-array')?.scrollIntoView({block:'center'})}}>
     {chant(i,j)}
    </button>))}</div>
  </details>
 </div>
}

function Vertical({example}:{example?:Example}){
 const [first,putFirst]=useState(String(example?.a??37)),[second,putSecond]=useState(String(example?.b??26))
 const [sub,subtract]=useState(example?.op==='-'),[step,seek]=useState(0)
 const a=Number(first),b=Number(second),v=sub?a-b:a+b
 const carry=sub?a%10<b%10:a%10+b%10>9
 const tens=Math.floor(a/10),next=Math.floor(b/10)
 const op=sub?'−':'＋'
 const tips=[
  '相同数位对齐。从右边的个位开始算。',
  sub?(carry?'个位不够减，向十位借 1 个十。':'个位够减，可以直接减。')
    :(carry?'个位满十，向十位进 1。':'个位没有满十，不用进位。'),
  (tens+(carry&&sub?-1:0))+' '+op+' '+next+(!sub&&carry?' ＋ 1':'')+' ＝ '+Math.floor(v/10)+'，得到 '+Math.floor(v/10)+' 个十。',
 ]
 function pick(t:string,write:(v:string)=>void){
  write(t.replace(/\D/g,'').slice(0,2));seek(0)
 }
 function digits(n:number){return [n>99?1:'',n>9?Math.floor(n/10)%10:'',n%10]}
 return <div className="tb-vertical">
  <div>
   <h2>竖式小帮手</h2><p className="muted">填两个不超过 99 的数。</p>
   <div className="tb-toggle">{['加法','减法'].map((t,i)=><button key={t} type="button" aria-pressed={sub===!!i}
     onClick={()=>{subtract(!!i);seek(0)}}>{t}</button>)}</div>
   <div className="tb-operand">
    <input inputMode="numeric" aria-label="第一个数" value={first} onChange={e=>pick(e.target.value,putFirst)}/>
    <b>{op}</b><input inputMode="numeric" aria-label="第二个数" value={second} onChange={e=>pick(e.target.value,putSecond)}/>
   </div>
   <button type="button" className="tb-quiet" onClick={()=>{seek(0);putFirst(second);putSecond(first)}}><ArrowLeftRight size={18}/>交换两个数</button>
   <p className="muted">试试下面的算式</p>
   <div className="tb-toggle">{[[37,26],[52,18],[68,47]].map(([x,y],i)=>
    <button type="button" key={i} onClick={()=>{seek(0);subtract(i===1);putFirst(''+x);putSecond(''+y)}}>{x}{i===1?'−':'＋'}{y}</button>)}</div>
  </div>
  {!first||!second||v<0?<p>{v<0?'先把大数放前面，再试一次。':'请把两个数都填好。'}</p>:
  <div className="tb-sums">
   <div className="tb-columns">
    <div><small/><small>百位</small><small>十位</small><small>个位</small></div>
    <div><b/>{digits(a).map((n,i)=><b key={i}>{n}</b>)}</div>
    <div><b>{op}</b>{digits(b).map((n,i)=><b key={i}>{n}</b>)}</div>
    {step>0&&carry&&<div className="tb-carry"><i/><i/><i>{sub?'借走 1':'进 1'}</i><i>{sub?'多 10':''}</i></div>}
    <div className="tb-result"><b/>{digits(v).map((n,i)=><b key={i}>{step===2||i===2&&step>0?n:''}</b>)}</div>
   </div>
   <p aria-live="polite">{step===1&&(a%10+(sub&&carry?10:0))+' '+op+' '+b%10+' ＝ '+(sub?(v%10):a%10+b%10)+'。'}{tips[step]}</p>
   <button type="button" className="tb-quiet" onClick={()=>seek((step+1)%3)}>{['算个位','算十位','再看一次'][step]}</button>
  </div>}
 </div>
}

function Counter({label,value,set,min,max}:{label:string;value:number;set:(n:number)=>void;min:number;max:number}){
 return <div className="tb-counter"><span>{label}</span>
  <button type="button" aria-label={label+'减一'} disabled={value<=min} onClick={()=>set(value-1)}><Minus size={18}/></button>
  <b>{value}</b><button type="button" aria-label={label+'加一'} disabled={value>=max} onClick={()=>set(value+1)}><Plus size={18}/></button>
 </div>
}
function Length(){
 const [a,left]=useState(2),[b,right]=useState(9)
 const [open,reveal]=useState(false)
 return <div className="tb-life">
  <h2>这根蓝条有多长？</h2>
  <Diagrams spec={{type:'ruler',values:[a,b]}}/>
  <Counter min={0} max={b-1} label="起点" value={a} set={n=>{left(n);reveal(false)}}/>
  <Counter min={a+1} max={12} label="终点" value={b} set={n=>{right(n);reveal(false)}}/>
  <button type="button" className="tb-quiet" onClick={()=>reveal(!open)}>{open?'再想一想':'看长度'}</button>
  {open&&<h3>{b} − {a} ＝ {b-a}（厘米）</h3>}
 </div>
}
function WalletTool(){
 const [coins,save]=useState<number[]>([])
 const total=coins.reduce((s,v)=>s+v,0)
 const value=(n:number)=>n>=100?n/100+' 元':n>=10?n/10+' 角':n+' 分'
 return <div className="tb-life">
  <h2>凑一凑，买东西</h2><p>1 元 ＝ 10 角　1 角 ＝ 10 分</p>
  <div className="tb-wallet">{[1000,500,100,50,10,5,2,1].map(n=>
    <button type="button" key={n} disabled={coins.length>=60} onClick={()=>save([...coins,n])}>
      {value(n)}<small>× {coins.filter(v=>v===n).length}</small>
    </button>)}</div>
  <h3 aria-live="polite">{Math.floor(total/100)} 元 {Math.floor(total/10)%10} 角 {total%10} 分</h3>
  <p className="muted">{coins.length>=60?'小钱包满啦！先取出几枚。':'如果一支铅笔 1 元 5 角，你会怎样付钱？'}</p>
  <div className="tb-toggle">
   <button type="button" disabled={!coins.length} onClick={()=>save(coins.slice(0,-1))}>拿回上一个</button>
   <button type="button" disabled={!coins.length} onClick={()=>save([])}>清空</button></div>
 </div>
}
function Directions(){
 const [turn,face]=useState(0)
 const dirs=['北','东北','东','东南','南','西南','西','西北']
 return <div className="tb-life">
  <h2>转个身，辨方向</h2>
  <div className="tb-compass">{dirs.map((d,i)=>
    <button key={i} type="button" style={{left:50+39*Math.sin(i*Math.PI/4)+'%',top:50-39*Math.cos(i*Math.PI/4)+'%'}}
     aria-pressed={i===turn} onClick={()=>face(i)}>{d}</button>)}
    <Compass size={95} style={{transform:'rotate('+(turn*45-45)+'deg)'}}/>
  </div>
  <p aria-live="polite">面向{dirs[turn]}，左边是{dirs[(turn+6)%8]}，右边是{dirs[(turn+2)%8]}。</p>
 </div>
}
const mathTools=[
 ['口诀点阵',Grid3X3,Dots],['加减竖式',Plus,Vertical],['拨钟',Clock3,()=> <Diagrams spec={{type:'clockwork',values:[8,15]}}/>],
 ['七巧板',Puzzle,()=> <Tangram editable/>],['读刻度',Ruler,Length],['小钱包',Wallet,WalletTool],['辨方向',Compass,Directions],['草稿纸',SquarePen,ScratchPad],
] as const
export function MathBox({query=''}:{query?:string}){
 const example=mathSample(query)
 const kind=example&&/[+-]/.test(example.op)?1:0
 const [active,select]=useState(kind),[epoch,reset]=useState(0)
 const Tool=mathTools[active][2]
 return <div>
  <div className="tb-math-tabs" role="group" aria-label="数学工具">{mathTools.map(([label,Icon],i)=>
   <button type="button" key={label} aria-pressed={active===i} onClick={()=>select(i)}><Icon size={21}/>{label}</button>)}</div>
  {query&&!example&&<p role="status">试试 6 × 7、42 ÷ 7 或者 37 ＋ 26。</p>}
  <section className="tb-panel tb-math" key={epoch}>
   {active===0?<Dots example={kind===0?example:undefined}/>:active===1?<Vertical example={kind===1?example:undefined}/>:active!==7&&<Tool/>}
   <div hidden={active!==7}><ScratchPad/></div>
   {active!==7&&<button type="button" className="tb-quiet tb-reset" onClick={()=>reset(epoch+1)}><RotateCcw size={17}/>恢复原样</button>}
  </section>
 </div>
}
