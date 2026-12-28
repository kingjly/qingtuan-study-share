import type {Question} from './model'
import {Listen} from './ui'

export const SEP=' ｜ '
export function Fields({q,values,edit,busy}:{q:Question;values:string[];edit:(a:string[])=>void;busy:boolean}){
 const frozen=!!q.answer
 const parts=q.answer?q.answer.split(SEP):values
 function update(i:number,v:string){
  const next=[...values]
  next[i]=v
  edit(next)
 }
 return <div className="multi-part">
  {q.fields!.map((f,i)=>{
   const retry=!frozen&&q.revise?.includes(i)&&parts[i]===q.last?.split(SEP)[i]
   return <div className={'sub-task'+(retry?' reconsider':'')} key={i}>
    <div className="part-heading"><span>{i+1}</span><b>{f.label}</b>{retry&&<em>再看看</em>}</div>
    {f.options.length?<div className="part-options" role="group" aria-label={f.label}>
      {f.options.map((opt,j)=><div key={opt} className="field-pair">
       <button className="field-opt" disabled={busy||frozen} data-value={opt} aria-pressed={parts[i]===opt} onClick={()=>update(i,opt)}>{opt}</button>
       {q.samples?.[opt]&&<Listen compact label={'听选项 '+(j+1)} clip={{src:q.samples[opt],lang:'en'}}/>}
      </div>)}</div>:
      <input className="field-number" aria-label={f.label} inputMode="numeric" maxLength={5} value={parts[i]||''} autoComplete="off" disabled={busy||frozen} onChange={e=>update(i,e.target.value.replace(/[^0-9]/g,''))}/>}
   </div>
  })}
 </div>
}
