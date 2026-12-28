import {lazy,Suspense,type ReactNode} from 'react'
import MathArt from './MathArt'
import {extras} from './PictureBook'
const Writer=lazy(()=>import('./Writer'))
const FirstStrokes=lazy(()=>import('./Writer').then(m=>({default:m.FirstStrokes})))
import type {Subject,Art as ArtSpec} from './model'

export function Mascot({size=56, happy=false}:{size?:number;happy?:boolean}){
 return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 100 100"><g stroke="#254638" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round">
 <path fill="#bde780" d="M50 27C20 27 7 48 6 69 4 91 25 94 49 94S95 91 94 71Q92 29 50 27Z"/>
 <path d="M49 29Q42 7 24 9Q26 27 49 29M50 27Q50 4 76 6Q73 27 50 27" fill="#5baf5f"/>
 <path d={happy?"M24 64q7-10 15 0m21 0q7-10 15 0M41 70q9 13 18 0":"M31 60v6m37-6v6M44 70q6 9 12 0"} fill="none"/>
 <path d="M20 54q3-9 14-13" stroke="#f3ffd9" strokeWidth="6"/>
 </g><g fill="#f88f6b"><ellipse cx="22" cy="73" rx="7" ry="4"/><ellipse cx="77" cy="73" rx="7" ry="4"/></g></svg>
}

export function SubjectPic({sub}:{sub:Subject}){
 return <svg viewBox="0 0 126 109" fill="none" aria-hidden="true" className="subject-pic">
 <ellipse cx="66" cy="95" rx="44" ry="6" opacity=".17" fill="currentColor"/>
 <g strokeLinecap="round" strokeLinejoin="round" strokeWidth="3.6">
 {sub==='c'?<g stroke="#733f34">
 <path d="M21 35 65 43l43-12 6 54-45 10-9-1-43-9Z" fill="#fc825a"/>
 <path d="M22 24q29-4 41 11 13-15 41-13l5 55q-30-3-44 11-13-12-42-9Z" fill="#fff9de"/>
 <path d="m64 36 1 50m-34-45q10-3 22 3M32 52q12-1 20 3m-19 9q14-2 21 2" stroke="#d5ab74" strokeWidth="3"/>
 <path d="m90 58 12-43q4-8 11-5 7 1 5 10l-16 44-12 9Z" fill="#ffba43"/>
 <path d="m100 23 15 5m-17 3 14 5m-21 21 10 5m-11 4 6 2" strokeWidth="3"/>
 <path d="M13 10q1 10 12 11Q14 23 13 32 10 22 3 21q8-1 10-11Z" fill="#ffce56" stroke="#dd7b31" strokeWidth="2"/>
 <path d="m48 40 2 29 7-7 6 8-1-34Z" fill="#ef7347" strokeWidth="2.8" transform="translate(-8 -13) rotate(-6 51 40)"/>
 </g>:sub==='m'?<g stroke="#2a5369">
 <g transform="rotate(-12 55 62)">
 <path d="M14 27h31L20 82h82v13H9Z" fill="#81c6ee"/>
 <path d="M18 25H9v71h93V82Z" fill="#8cd5f8"/>
 <path d="m26 54 31 25H26Z" fill="#e9f8fd"/>
 <path d="M20 89v6m12-6v6m12-6v6m12-6v6m12-6v6m12-6v6" strokeWidth="2.6"/>
 </g>
 <g transform="rotate(12 79 42)">
 <rect x="54" y="10" width="55" height="69" rx="10" fill="#539ed4"/><rect x="51" y="7" width="55" height="67" rx="10" fill="#a5dffd"/>
 <rect x="59" y="15" width="39" height="16" rx="4" fill="#f9ffe7"/>
 <path d="M67 22v3m22-3v3m-14 0q3 4 6 0" strokeWidth="2.8"/>
 <path d="M65 40h1m12 0h1m-14 10h1m12 0h1m-14 11h1m12 0h1" strokeWidth="6"/>
 <rect x="88" y="38" width="9" height="26" rx="4" fill="#ffba4c" strokeWidth="2.7"/></g>
 <path d="M36 4v18m-9-9h18m64 58 11 11m0-11-11 11" stroke="#ef9053" strokeWidth="5"/>
 </g>:<g stroke="#563f75">
 <path d="M32 28h57q15 1 15 11v25q1 13-11 15l4 15-19-14H50q-15 0-17-11Z" fill="#c89aed"/>
 <path d="M25 12h45q16 0 16 16v25q0 13-13 13H45L25 81l2-15Q12 65 12 53V27q1-15 13-15Z" fill="#fff8db"/>
 <path d="m29 53 10-27h4l10 27m-19-9h14M63 52V34m0 4q11-10 11 2v12" stroke="#935dba" strokeWidth="5.3"/>
 <circle cx="106" cy="28" r="12" stroke="#a55e34" fill="#ffc455"/>
 <path d="M110 9q1-7 6-7M89 84l-19-1m-10 1h-8" stroke="#b890d9"/>
 <path d="m108 49 12-4-2 9 5 7-10 1-6 8-5-9-9-2 6-7-1-10Z" fill="#ffcd55" stroke="#75486c" strokeWidth="3"/>
 </g>}
 </g></svg>
}

const icons:Record<string,ReactNode>={
 apple:<><path fill="#ec6251" d="M50 29C18 9 4 48 23 77q10 18 27 10 17 8 27-10C96 48 82 9 50 29Z"/><path d="M51 35Q51 17 37 9" fill="none"/><path fill="#91c757" d="M50 24Q52 5 76 8 69 28 50 24Z"/><path d="M25 44q1-8 9-9" stroke="#ffc8a7" strokeWidth="6"/></>,
 pear:<><path fill="#b5d659" d="M49 21Q31 20 32 39C30 54 13 52 16 74q5 19 34 17t32-20Q83 60 68 43q-1-23-19-22Z"/><path d="m49 25 8-18"/><path d="M54 17Q69 2 79 19 67 26 54 17Z" fill="#75b251"/><path d="M28 68q2-8 10-13" stroke="#f4f9b2" strokeWidth="6"/></>,
 pumpkin:<><path fill="#7ea94f" d="M44 36q6-11-1-22l12-5q8 11 1 27Z"/><ellipse cx="50" cy="56" rx="44" ry="29" fill="#fe9040"/><ellipse cx="50" cy="56" rx="28" ry="32" fill="#fca33b"/><ellipse cx="50" cy="56" rx="13" ry="33" fill="#ffb545"/></>,
 orange:<><circle fill="#ffac32" cx="50" cy="56" r="35"/><path d="M49 25Q43 5 69 8q-1 13-20 17Z" fill="#91c957"/><path d="M31 39q-4 1-6 9" stroke="#ffe293" strokeWidth="6"/><path d="m68 66 1-2m-11 7 1-1m10-15 2 1" stroke="#dd8033"/></>,
 potato:<><path d="M22 33Q36 27 52 17C83 8 94 53 78 67 49 98 10 88 11 61q-1-18 11-28Z" fill="#e0b06d"/><path d="M24 57h1m31-23h2m-7 32h1m18-16h1M39 46h1M32 68h2" stroke="#926435" strokeWidth="6"/></>,
 autumn:<><path d="M9 83q12-9 38-8t44 8" fill="#f7b740"/><path fill="#bd7e40" d="M44 82l6-38h8l-1 38Z"/><path d="M47 53C27 71 5 47 24 30c0-23 26-29 38-17q22-1 20 28 5 19-20 20Z" fill="#f59532"/><path d="m49 56-9-19m13 15 12-17"/><path fill="#db7745" d="M12 66q13-1 13 10-16 3-13-10m79-9q-15-2-16 10 11 5 16-10"/></>,
}
export function Picture({name}:{name:string}){
 return <svg aria-hidden="true" className="picture" viewBox="0 0 100 100" fill="none" stroke="#68452f" strokeWidth="3.4" strokeLinejoin="round" strokeLinecap="round">
 {icons[name]||extras[name]}</svg>
}

export function Diagram({spec,filled=0,onFill}:{spec:ArtSpec;filled?:number;onFill?:(v:number)=>void}){
 const {type,values}=spec
 if(type==='hanzi')return <strong className="big-char">{String(values[0])}</strong>
 if(type==='startHanzi')return <Suspense fallback={<span>正在打开田字格…</span>}><FirstStrokes ch={String(values[0])}/></Suspense>
 if(type==='writing')return <Suspense fallback={<span>正在打开田字格…</span>}><Writer chars={values.map(String)}/></Suspense>
 if(type==='picture')return <Picture name={String(values[0])}/>
 if(type==='pack'){
   const [n,d,f]=values.map(Number)
   const grouped=f||Math.min(filled,Math.floor(n/d))
   const left=n-grouped*d
   const pieces=(v:number)=>Array.from({length:v},(_,i)=><Mascot size={n>28?23:30} key={i}/>)
   return <div className="pack">
     <div className="pack-parts" role="img" aria-label={'已装满 '+grouped+' 盒，每盒 '+d+' 个，外面有 '+left+' 个'}>
      {Array.from({length:grouped},(_,i)=><div key={i} className="pack-box">{pieces(d)}</div>)}
      <div className="pack-left">{pieces(left)}</div>
     </div>
     {!f&&onFill?<div className="pack-controls">
        <button disabled={!grouped} onClick={()=>onFill(grouped-1)}>取出一盒</button>
        <b>{grouped} 盒 · 剩 {left} 个</b>
        <button disabled={left<d} onClick={()=>onFill(grouped+1)}>装满一盒</button>
     </div>:<div className="hint-count">已装 {grouped} 盒　外面有 {left} 个</div>}
   </div>
 }
 return <MathArt spec={spec}/>
}

