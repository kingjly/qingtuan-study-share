/* Test harness only. Bundled into .work and never included in the family app. */
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Practice} from '../client/src/Practice'
import '../client/src/style.css'
import '../client/src/family.css'
import '../client/src/autumn.css'

const mount=document.getElementById('test')!
// Each artificial screen gets one isolated React lifetime. This also releases audio refs and queued effects.
const ignore=()=>{}
let cat
const mute={learn:ignore,back:ignore,dispatch:ignore,busy:false,status:'',warning:'',offline:false}
function check(q,stage){
 const controls=[]
 const bad=[]
 const under=[]
 const area=document.querySelector('.question')
 if(!area)return {missing:q.id}
 for(const el of document.querySelectorAll('main,header,h1,.skill-label,.passage,.option,.dot-row,.sum-board,div.diagram,.feedback,.lines .english,.verse,button,summary,.number-entry,.practice-check,input:not([type=checkbox]),select,.action')){
  const r=el.getBoundingClientRect()
  if(!r.height)continue
  const name=el.tagName.toLowerCase()+'.'+el.className
  if(r.left<-.5||r.right>innerWidth+.5||(el.scrollWidth>el.clientWidth+3&&el.clientWidth&&el.tagName!=='SELECT')){
   bad.push([name,Math.round(r.left),Math.round(r.right),el.scrollWidth-el.clientWidth])
  }
  if(el.tagName==='BUTTON'){
    if(Math.min(r.width,r.height)<40)under.push(name)
    if(!el.disabled)controls.push([name,r])
  }
 }
 for(let i=0;i<controls.length;i++){
   const [a,r]=controls[i]
   for(const [b,s] of controls.slice(i+1)){
    if(Math.min(s.right,r.right)-Math.max(s.left,r.left)>2&&Math.min(s.bottom,r.bottom)-Math.max(s.top,r.top)>2)
        bad.push(['overlap',a,b])
   }
 }
 return {id:q.id,lesson:q.lesson.slice(0,6),stage,kind:q.kind,art:q.art?.type,bad,under,
         excess:Math.max(0,document.documentElement.scrollWidth-innerWidth),height:Math.ceil(area.getBoundingClientRect().height)}
}
window.prepare=c=>{cat=c}
window.measure=batch=>batch.map(({q,stage})=>{
  const activity={questions:[q],plan:{lesson:q.lesson,items:[q.id],source:'free',id:'test',stage:'review',done:0,total:1}}
  const root=createRoot(mount)
  flushSync(()=>root.render(<Practice key={q.id+stage} home={{tasks:[]}} activity={activity} catalog={cat} {...mute}/>))
  try{return check(q,stage)}finally{root.unmount()}
})

