import type {Answer,Reply} from './model'

export class RequestError extends Error {
 constructor(message:string, public status:number){super(message)}
}
const TAB_KEY='qingtuan:parent-tab'
let liveKey=''
function requestHeaders(path:string){
 const headers:Record<string,string>={'X-Qingtuan':'home'}
 try{liveKey=sessionStorage.getItem(TAB_KEY)||liveKey}catch{/* in-memory access still works */}
 if(path==='unlock'&&!liveKey){
   liveKey=identifier()
   try{sessionStorage.setItem(TAB_KEY,liveKey)}catch{/* refresh will lock the parent area */}
 }
 if(liveKey)headers['X-Qt-Tab']=liveKey
 if(path==='lock'||path==='forget'){
   liveKey=''
   try{sessionStorage.removeItem(TAB_KEY)}catch{/* memory cleared */}
 }
 return headers
}
let switching:Promise<unknown>|undefined
let sessionRevision=0
export async function api<T>(path:string,body?:unknown,method=body===undefined?'GET':'POST'):Promise<T>{
 // A password change rotates the cookie. A poll already on the wire can still
 // carry the old cookie and must not log out the parent who just changed it.
 if(path==='unlock'){
   sessionRevision++
   const inFlight=request<T>(path,body,method)
   switching=inFlight
   try{return await inFlight}
   finally{if(switching===inFlight)switching=undefined;sessionRevision++}
 }
 const readSession=method==='GET'&&(path==='gate'||path.startsWith('parent/'))
 if(readSession&&switching)await switching.catch(()=>{})
 const revision=sessionRevision
 try{
   const result=await request<T>(path,body,method)
   return readSession&&revision!==sessionRevision?api<T>(path,body,method):result
 }catch(e){
   if(readSession&&revision!==sessionRevision&&e instanceof RequestError&&e.status===403)
     return api<T>(path,body,method)
   throw e
 }
}
async function request<T>(path:string,body:unknown,method:string):Promise<T>{
 const controller=new AbortController()
 const timeout=setTimeout(()=>controller.abort(),/restore|backup/.test(path)?90000:path.startsWith('assist/')?80000:path.includes('network')?16000:9000)
 try {
   const binary=body instanceof Blob
   const headers=requestHeaders(path)
   if(binary&&path==='parent/restore')headers['X-Confirm']='restore'
   if(body!==undefined)headers['Content-Type']=binary?'application/octet-stream':'application/json'
   const res=await fetch('/api/'+path,{method,headers,signal:controller.signal,
      body:binary?body:body!==undefined?JSON.stringify(body):undefined,cache:'no-store'})
   if(!res.ok){
     if(res.status===401 || res.status===403 && path.startsWith('parent/'))window.dispatchEvent(new Event('qt:session'))
     const err=await res.json().catch(()=>null)
     throw new RequestError(err?.detail||'主机暂时没有完成这一步，请重试。',res.status)
   }
   if(path==='parent/backup'||path.startsWith('parent/tutor/image/'))return await res.blob() as T
   return await res.json() as T
 }catch(e){
   if(e instanceof RequestError)throw e
   throw new RequestError('没有连上家里的电脑。检查一下 Wi-Fi 和电脑上的青团学堂。',0)
 }finally{clearTimeout(timeout)}
}
export function identifier(){
 return Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('')
}
const PREFIX='qingtuan:pending:'
export function pending():Answer[]{
 const items:Answer[]=[]
 try{
  for(let i=0;i<localStorage.length;i++){
   const key=localStorage.key(i)
   if(key?.startsWith(PREFIX)){
    try{
     const item=JSON.parse(localStorage.getItem(key)!)
     if(item&&typeof item.id==='string'&&key===PREFIX+item.id&&typeof item.work==='string')items.push(item)
    }catch{/* Skip a corrupted cache entry, while preserving other queued answers. */}
   }
  }
 }catch{/* Private windows can disable storage. */}
 return items
}
export function keep(event:Answer){
 try{localStorage.setItem(PREFIX+event.id,JSON.stringify(event));return true}catch{return false}
}
export function remove(event:Answer){
 try{localStorage.removeItem(PREFIX+event.id)}catch{/* memory-only retry */}
}
export async function send(event:Answer){
 try{
  const reply=await api<Reply>('event',event)
  remove(event)
  return reply
 }catch(e){
   if(e instanceof RequestError && [400,404,409,410,422].includes(e.status))remove(event)
   throw e
 }
}

