type ClassEntry={id:string;ids:string[];name:string;kind:'read'|'write'|'poly';py:string}
export type Character={strokes:number;readings:string[];classes:ClassEntry[];examples:string[]}
export type Word={py:string;src:string;lessons:string[];note?:string}
export type English={text:string;translation:string;src:string;lesson:string;picture?:string;lessons?:string[];example?:English}
export type ToolboxData={
 lessons:Record<string,{code:string;book:string;title:string}>
 hanzi:Record<string,Character>;words:Record<string,Word>;syllables:Record<string,string>
 english:English[];sentences:English[]
}

const tones=['\u0304','\u0301','\u030c','\u0300']
function syllable(text:string){
 const nfd=text.normalize('NFD').replaceAll('u\u0308','v')
 const tone=tones.findIndex(sign=>nfd.includes(sign))+1
 return nfd.replace(/[\u0300\u0301\u030c\u0304]/g,'')+(tone||5)
}
function normalize(text:string){
 return text.toLowerCase().trim().replaceAll('u:','v').replaceAll('ü','v').replace(/[\s’']/g,'')
}
type SearchCandidate={term:string;py:string;course:boolean;code:string;plain:string}
export function pinyinIndex(data:ToolboxData):SearchCandidate[]{
 const list:SearchCandidate[]=[]
 function add(term:string,py:string,course:boolean){
  const code=py.split(' ').map(syllable).join('')
  list.push({term,py,course,code,plain:code.replace(/[1-5]/g,'')})
 }
 for(const [ch,entry] of Object.entries(data.hanzi))
  for(const py of entry.readings)add(ch,py,!!entry.classes.length)
 for(const [word,entry] of Object.entries(data.words))add(word,entry.py,!!entry.lessons.length)
 return list
}

export function pinyinSearch(list:SearchCandidate[],query:string){
 const marked=normalize(query)
 const plain=marked.normalize('NFD').replaceAll('u\u0308','v').replace(/[\u0300\u0301\u030c\u0304]/g,'')
 if(!plain||!/^[a-z1-5]+$/.test(plain))return []
 const results:{term:string;py:string;rank:number}[]=[]
 const numeric=/[1-5]/.test(plain)
 for(const entry of list){
  const value=numeric?entry.code:marked!==plain?normalize(entry.py):entry.plain
  if(!value.startsWith(marked))continue
  results.push({term:entry.term,py:entry.py,rank:(value===marked?0:2)+(entry.course?0:1)})
 }
 return results.sort((a,b)=>a.rank-b.rank)
}
export function cleanEnglish(s:string){
 return s.trim().toLowerCase().replaceAll('’',"'").replace(/[.!?,。！？，]/g,'').replace(/\s+/g,' ')
}
export function matchEnglish(data:ToolboxData,query:string,lesson:string){
 const key=cleanEnglish(query)
 const rank=(row:English)=>{
  const text=cleanEnglish(row.text), translation=cleanEnglish(row.translation)
  if(!key||text===key||translation===key)return 0
  if(text.startsWith(key)||translation.startsWith(key))return 1
  if(text.includes(key)||translation.includes(key))return 2
  return 3
 }
 return data.english.filter(row=>(!lesson||row.lessons?.includes(lesson))&&rank(row)<3)
  .sort((a,b)=>rank(a)-rank(b))
}
export function sentenceFor(data:ToolboxData,row:English){
 if(row.example)return row.example
 const target=cleanEnglish(row.text)
 const phrase=(s:English)=>{
  const sample=' '+cleanEnglish(s.text)+' '
  return ['','s','es'].some(end=>sample.includes(' '+target+end+' '))
 }
 // Avoid illustrating "short in height" with the example of a short tail.
 const same=data.sentences.find(s=>s.lesson===row.lesson&&phrase(s))
 return same??(data.english.some(w=>w.text===row.text&&w.translation!==row.translation)
  ?undefined:data.sentences.find(phrase))
}
