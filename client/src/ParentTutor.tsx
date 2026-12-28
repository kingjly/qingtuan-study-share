import {useEffect,useRef,useState} from 'react'
import {Sparkles,ScanLine,ChevronRight,NotebookPen,ShieldCheck,KeyRound,Settings2,FilePlus2,ClipboardCheck,PencilLine,Check,Clock3,Trash2,RefreshCw,BookPlus,ArrowLeft,Plus,Camera,ArrowRight,RotateCcw,LockKeyhole} from 'lucide-react'
import {api,identifier} from './api'
import {message,go,subjects,subkeys,offset,type Catalog,type Home,type Gate,type Subject} from './model'
import {Alert,Loading} from './ui'
import {PhotoPad,kindName,stageName,type Brief} from './Tutor'

const flash='deepseek-v4.1-flash',m4='minimax-m4'
const models=[flash,m4]
const modelName=(v:string)=>v===flash?'DeepSeek V4.1 Flash':v===m4?'MiniMax M4':v.startsWith('mimo-')?'MiMo V2.6 Flash':v.includes('tts')?'BytePlus 语音':v||'本地题库'
const mediaOptions=[
 ['handwriting','手写识别','只在孩子确认后发送手写区。需要 DeepSeek 图片测试通过。'],
 ['transcribe','短录音转文字','启用网页收音，孩子确认后将不超过 12 秒的录音交给 MiMo 转写。'],
 ['dialogue','题内 AI 对话','孩子确认后，把本题和最近三轮对话交给 DeepSeek。需要文字测试通过。'],
 ['speak','云端朗读','优先使用设备本地声音。孩子点云端朗读后，发送青团刚才的回答给 BytePlus。']
] as const
type MediaOptions=Record<(typeof mediaOptions)[number][0],boolean>
type Capability={text:boolean;image:boolean;textError?:string;imageError?:string}
type Profile=MediaOptions&{epoch:string;enabled:boolean;ready:boolean;photos:boolean;limit:number;used:number;remaining:number;caps:Record<string,Capability>;check:{running:boolean;note:string};docs:Brief[];usage:{model:string;kind:string;elapsed:number;result:string;tokens:number}[]}
type Props={catalog:Catalog;gate:Gate;home:Home;route:string[]}
type Place={lesson:string;topic:string}
type Row={num:string;prompt:string;body:string;kind:'choice'|'number'|'open';options:string[];answer:string;why:string;hints:string[];tag:string;read:string;decision:string;review:string;flag:string;src:string;deep:boolean;points:string;figure:string;due?:string;fixed?:string;needsReview?:boolean;attempts?:{day:string;text:string;parent?:string}[]}
type Doc=Omit<Brief,'title'|'note'>&{picture:boolean;cancelled?:boolean;guidance?:{num:string;level:number;tip:string}[]; data:{title:string;config?:{source?:string;ref?:string;scope:string;lane:string};focus?:string[];category?:string;samples?:{num:string;prompt:string;read?:string;rubric?:string;expected:string;actual:string;reason:string;ok:boolean}[];items:Row[];day?:string;task?:string;lesson?:string;topic?:string;expected?:number;numbers?:string[];note?:string;partial?:boolean;alternatives?:Row[];point?:string;tip?:string;decision?:string;answer?:string;ahead?:boolean;work?:string}}
const pages=[['inbox','待核对',ClipboardCheck],['photos','作业与试卷',ScanLine],['new','智能出题',BookPlus],['history','辅导记录',Clock3],['config','配置',Settings2]] as const
const openDoc=(r:Brief)=>go('parent/ai/doc/'+r.id)
function waiting(r:Brief){return !!r.requested||(r.state==='ready'&&r.kind==='judge')||['waiting','draft','working','failed'].includes(r.state)}
export function TutorLink({from,lesson,day,amount}:{from:string;lesson?:string;day?:string;amount?:number}){
 const [count,set]=useState(0)
 useEffect(()=>{api<Profile>('parent/tutor').then(p=>set(p.docs.filter(waiting).length)).catch(()=>{})},[from])
 const config=from==='settings',tasks=from==='tasks'
 return <a className="ai-parent-link" href={'#parent/ai/'+(config?'config':tasks&&lesson?'new/lesson/'+lesson+'/'+day+'/'+amount:tasks?'new':'inbox')}>
  <span className="ai-badge">{config?<KeyRound/>:<Sparkles/>}</span><span><b>{config?'AI 辅导设置':tasks?'智能出题与导入试卷':'AI 辅导'}</b>
  <small>{config?'OpenDesign 密钥、能力检测与用量':tasks?'从课次、专项和错题中选取练习范围':count?count+' 项待处理 · 查看原图与建议':'拍照批改、试卷识别与辅导记录'}</small></span><ChevronRight/>
 </a>
}

export function ParentTutor(props:Props){
 const {route,gate}=props
 const tab=route[2]||'inbox'
 const [p,set]=useState<Profile>(),[err,error]=useState('')
 function refresh(){api<Profile>('parent/tutor').then(r=>{set(r);error('')}).catch(e=>error(message(e)))}
 useEffect(()=>{refresh()},[])
 const watching=!!p&&(p.check.running||p.docs.some(d=>d.state==='working'))
 useEffect(()=>{const t=window.setInterval(()=>{if(!document.hidden)refresh()},watching?2200:18000);return()=>clearInterval(t)},[watching])
 if(!p)return err?<Alert msg={err} retry={refresh}/>:<Loading/>
 const todo=p.docs.filter(waiting)
 return <div className="tutor">
 <div className="ai-top"><div><h1><Sparkles size={25}/> AI 辅导</h1><p>{p.enabled?'文字辅导已开启'+(p.photos?' · 图片需逐页确认':' · 图片已暂停'):p.ready?'云端已暂停，仍可使用本地题库':'本地模式 · 云端尚未启用'}</p></div>
 <a href="#parent/ai/config" className="ai-counter">{p.ready?'今天还可用 '+p.remaining+' / '+p.limit+' 次':'配置模型'}<ChevronRight size={17}/></a></div>
 <nav className="ai-nav">{pages.map(([k,t,Icon])=><a key={k} href={'#parent/ai/'+k} aria-current={tab===k?'page':undefined}><Icon size={18}/>{t}{k==='inbox'&&todo.length>0?' '+todo.length:''}</a>)}</nav>
 <Alert msg={err} retry={refresh}/>
 {tab==='inbox'&&<InkReview epoch={p.epoch}/>}
 {tab==='config'?<><Config p={p} local={gate.local} refresh={refresh} key={String(p.ready)+String(p.enabled)+String(p.photos)}/>{p.enabled&&p.caps[flash]?.text&&gate.local&&<SampleCheck p={p}/>}</>:
  tab==='new'?<Generate {...props} p={p}/>:
  tab==='photos'?<Upload p={p}/>:tab==='doc'?<RecordView key={route[3]} {...props} p={p} refresh={refresh}/>:
  <Inbox list={tab==='history'?p.docs:todo} history={tab==='history'} refresh={refresh}/>}
 </div>
}

function SampleCheck({p}:{p:Profile}){
 const [sub,subject]=useState('c'),[kind,which]=useState('judge'),[group,pick]=useState(0)
 const [busy,wait]=useState(false),[err,error]=useState('')
 async function run(){
  wait(true);error('')
  try{openDoc(await api<Brief>('parent/tutor/audit',{epoch:p.epoch,seed:identifier(),subject:sub,kind,group}))}
  catch(e){error(message(e))}finally{wait(false)}
 }
 return <section className="ai-paper"><details><summary>用样例抽查 DeepSeek</summary>
 <p className="ai-sub">每次用一组 10 题抽查，只发送内置样例或出题要求，不使用孩子的记录。每科每项共三组。批量抽查和孩子单题练习的结果可能有差异。</p>
 <div className="ai-grid"><label>学科<select value={sub} onChange={e=>subject(e.target.value)}><option value="c">语文</option><option value="m">数学</option><option value="e">英语</option></select></label>
 <label>项目<select value={kind} onChange={e=>which(e.target.value)}><option value="judge">判题与人工标准对照</option><option value="generate">出题供家长核查</option></select></label></div>
 <label>样例组<select value={group} onChange={e=>pick(Number(e.target.value))}>{[0,1,2].map(i=><option key={i} value={i}>第 {i+1} 组</option>)}</select></label>
 <button className="soft" disabled={busy||!p.remaining} onClick={run}>发送这组样例 · 使用 1 次</button><Alert msg={err}/>
 <p className="ai-sub">从“辅导记录”查看结果。每科 30 次判定建议至少 27 次符合标准。出题的答案、范围和解法需另行核查。</p></details></section>
}

type OriginalInk={day:string;lesson:string;work:string;prompt:string;why:string}
function InkReview({epoch}:{epoch:string}){
 const [list,set]=useState<OriginalInk[]>([]),[err,error]=useState('')
 const [image,show]=useState<{work:string;image:string}>()
 const [busy,wait]=useState(false)
 useEffect(()=>{api<OriginalInk[]>('parent/ink').then(set).catch(e=>error(message(e)))},[epoch])
 async function read(work:string,done=false){
  wait(true);error('')
  try{
   if(done){await api('parent/ink/clear',{work,epoch});set(l=>l.filter(i=>i.work!==work));show(undefined)}
   else {const r=await api<{image:string}>('parent/ink/'+work);show({work,image:r.image})}
  }catch(e){error(message(e))}finally{wait(false)}
 }
 if(!list.length&&!err)return null
 return <section className="ai-paper qt-ink-review"><h2>孩子请你看笔迹 · {list.length}</h2>
  <p className="ai-sub">只在家庭主机保留七天，不随学习备份导出。对照原稿核对，抽查结果仍在专项简报登记。</p>
  <Alert msg={err}/>
  {list.map(item=><article key={item.work}><small>{item.day} · {item.lesson}</small><p>{item.prompt}</p>
   {image?.work===item.work?<><img alt="孩子提交的原笔迹" src={'data:image/jpeg;base64,'+image.image}/><p>{item.why}</p>
   <div className="qt-row"><button className="line" onClick={()=>show(undefined)}>收起</button><button className="soft" disabled={busy} onClick={()=>read(item.work,true)}>已核对，删除笔迹</button></div></>:
   <button className="soft" disabled={busy} onClick={()=>read(item.work)}>看原稿</button>}</article>)}
 </section>
}
function Config({p,local,refresh}:{p:Profile;local:boolean;refresh:()=>void}){
 const [key,put]=useState(''),[active,enable]=useState(p.enabled),[photos,allow]=useState(p.photos)
 const [limit,set]=useState(p.limit),[busy,wait]=useState(false),[err,error]=useState(''),[msg,say]=useState('')
 const [media,toggle]=useState<MediaOptions>({handwriting:p.handwriting,transcribe:p.transcribe,dialogue:p.dialogue,speak:p.speak})
 const [remove,confirm]=useState(false)
 async function control(action:string){
  if(busy)return
  wait(true);error('');say('')
  try{
   const request=api('parent/tutor/control',{epoch:p.epoch,action,key:action==='save'?key.trim():'',enabled:active,photos,limit,...media})
   put('');await request;refresh();confirm(false)
   if(action==='set')say('辅导设置已保存。')
   if(action==='pause')enable(false)
  }catch(e){error(message(e))}finally{wait(false)}
 }
 const checking=p.check.running
 return <>
 <section className="ai-paper">
 <div className="ai-space"><h2><KeyRound/>连接 OpenDesign</h2><span className="ai-tag">{p.ready?'密钥已加密保存':'尚未配置'}</span></div>
 {local?<><p className="ai-sub">所有模型共用一份密钥，仅保存在这台电脑的 Windows 账户下。测试会发送随机数字和测试图片，最多调用 4 次。通过后再选择要开启的服务。</p>
 <div className="ai-fieldbar"><label>OpenDesign API Key<input type="password" autoComplete="new-password" maxLength={1024} value={key} placeholder={p.ready?'填入新密钥可替换原配置':'在本机粘贴密钥'} onChange={e=>put(e.target.value)}/></label>
 <button className="primary" disabled={busy||checking||key.trim().length<8} onClick={()=>control('save')}><ShieldCheck size={18}/>测试并保存</button></div>
 <div className="ai-space"><a className="ai-anchor" href="https://open-design.ai/cloud/api-keys" target="_blank" rel="noreferrer">管理 OpenDesign 密钥 ↗</a>
 {p.ready&&<div className="buttons"><button className="ai-small" disabled={busy||checking} onClick={()=>control('test')}>重新测试</button><button className="ai-small ai-red" onClick={()=>confirm(!remove)}>删除密钥</button></div>}</div>
 {remove&&<div className="ai-callout"><p>删除后会暂停云端辅导，历史学习记录会保留。此操作不会注销 OpenDesign 账户中的密钥。</p><div className="buttons"><button className="line" onClick={()=>confirm(false)}>取消</button><button className="danger" onClick={()=>control('delete')}>确认删除</button></div></div>}
 {p.check.note&&<p role="status" className={checking?'ai-thinking':'ai-callout'}>{p.check.note}</p>}</>:<p>请在 Windows 主机的家长中心配置密钥与权限。</p>}
 <div className="ai-models">{models.map(m=>{
  const cap=p.caps[m]
  return <div key={m}><b>{modelName(m)}</b><small>{m===flash?'作业、判题、讲解和出题':'试卷结构与图文识别'}</small>
  <div className="ai-pills">{(['text','image'] as const).map(k=><span className={cap?.[k]?'ai-tag':'ai-neutral'} key={k}>{k==='text'?'文字':'图片'} · {cap?(cap[k]?'已通过':'未通过'):'待测试'}</span>)}</div>
  {(cap?.imageError||cap?.textError)&&<p className="ai-sub">{cap.textError||cap.imageError}</p>}</div>
 })}</div>
 <Alert msg={err}/>
 </section>
 <section className="ai-paper">
 <div className="ai-space"><h2><ShieldCheck/>权限与用量</h2><b>今天已用 {p.used} 次</b></div>
 <progress className="ai-meter" max={p.limit} value={Math.min(p.used,p.limit)}/>
 {local&&<>
 <label className="ai-switch"><input type="checkbox" disabled={!p.ready} checked={active} onChange={e=>{enable(e.target.checked);if(!e.target.checked)allow(false)}}/><span><b>开启云端辅导</b><small>按需发送当前题目、作答和评分要点。请勿输入姓名、学校等隐私信息。</small></span></label>
 <label className="ai-switch"><input type="checkbox" disabled={!p.ready||!active} checked={photos} onChange={e=>allow(e.target.checked)}/><span><b>允许发送已核对的图片</b><small>每一页仍须家长单独确认。家庭访问使用局域网 HTTP，敏感资料请在主机处理。</small></span></label>
 <h3>手写和语音</h3>
 <p className="ai-sub">这四项默认关闭。语音转写和云端朗读未包含在密钥测试中，需要实际请求验证订阅权限。一次录音转写、问答和云端朗读分别计数。</p>
 {mediaOptions.map(([key,label,tip])=><label className="ai-switch" key={key}>
  <input type="checkbox" disabled={!active||!p.ready||key==='handwriting'&&!p.caps[flash]?.image||key==='dialogue'&&!p.caps[flash]?.text}
    checked={active&&media[key]} onChange={e=>toggle({...media,[key]:e.target.checked})}/><span><b>{label}</b><small>{tip}</small></span></label>)}
 <p className="ai-sub">键盘听写的联网方式由设备决定。家庭 Wi-Fi 上直接按住说话需要在家庭设置中开启安全入口。</p>
 <div className="ai-fieldbar"><label>全家每日调用上限<input type="number" min="1" max="300" value={limit||''} onChange={e=>set(Number(e.target.value))}/></label><button className="primary" disabled={busy||checking||limit<1||limit>300} onClick={()=>control('set')}>保存权限与上限</button></div>
 <p className="ai-sub">每次测试、生成、批改和补测都计入。次数不等于金额，订阅和赠送额度用尽后可能扣 API 钱包。保存设置会中止待处理的云端任务。</p>
 {(p.enabled||checking)&&<button className="line" onClick={()=>control('pause')}>暂停所有新请求</button>}
 {msg&&<p className="ai-reply" role="status">{msg}</p>}</>}
 <details><summary>今天的调用明细 · 最近 30 次</summary>
 {p.usage.map((u,i)=><div className="ai-list-row" key={i}><div><b>{kindName[u.kind]||u.kind}</b><small>{modelName(u.model)} · {(u.elapsed/1000).toFixed(1)} 秒 · {u.tokens} tokens</small></div><small>{u.result}</small></div>)}
 {!p.usage.length&&<p>今天还没有调用记录。</p>}</details>
 </section>
 </>
}

function Inbox({list,history,refresh}:{list:Brief[];history:boolean;refresh:()=>void}){
 const [filter,show]=useState('')
 const seen=list.filter(d=>!filter||d.kind===filter)
 return <>
 {!history&&<div className="ai-options">
 <a href="#parent/ai/photos"><div className="ai-badge"><ScanLine/></div><div><b>看作业，录试卷</b><small>上传一页，逐题核对</small></div><ChevronRight/></a>
 <a href="#parent/ai/new"><div className="ai-badge"><BookPlus/></div><div><b>智能出题</b><small>按课次、专项或错因选题</small></div><ChevronRight/></a>
 </div>}
 <section className="ai-paper"><div className="ai-space"><h2>{history?'辅导记录':'需要你看看'} · {seen.length}</h2><button className="ai-small" onClick={refresh}><RefreshCw size={16}/>刷新</button></div>
 {history&&<select aria-label="记录类型" value={filter} onChange={e=>show(e.target.value)}><option value="">所有类型</option>{Object.entries(kindName).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select>}
 {!seen.length&&<div className="ai-empty"><ClipboardCheck size={32}/><p>{history?'还没有辅导记录。':'暂时没有待核对的内容。'}</p><small>孩子提交的作业和开放题建议会在这里出现。</small></div>}
 {seen.map(d=><a href={'#parent/ai/doc/'+d.id} className="ai-list-row" key={d.id}>
 <div><small>{kindName[d.kind]}　{d.created.slice(5,16).replace('T',' ')}</small><b>{d.title}</b><small>{d.requested?d.requested+' 项订正等你看看':d.note||modelName(d.model)}</small></div>
 <span className={d.state==='failed'||d.state==='draft'?'ai-warn':'ai-tag'}>{d.requested?'订正待确认':stageName[d.state]}</span><ChevronRight size={17}/></a>)}</section>
 </>
}

function Upload({p}:{p:Profile}){
 const [paper,choose]=useState(false)
 return <section className="ai-paper">
 <div className="tabs"><button aria-pressed={!paper} onClick={()=>choose(false)}><Camera size={17}/>已写作业</button><button aria-pressed={paper} onClick={()=>choose(true)}><FilePlus2 size={17}/>空白试卷</button></div>
 <PhotoPad key={String(paper)} kind={paper?'paper':'photo'} epoch={p.epoch} done={openDoc}/>
 <p className="ai-sub">未核对的图片在主机最多保留 7 天，不进入学习备份。家长核对完成或删除后，清除主机暂存图。</p>
 </section>
}


function mapped(sub:string){return sub==='m'?'calc':sub==='c'?'phrase':'dialog'}
function Scope({value,change,catalog,home,scope='lesson'}:{value:Place;change:(v:Place)=>void;catalog:Catalog;home:Home;scope?:string}){
 const sub=value.lesson?.[0] as Subject
 const lessons=catalog.lessons.filter((l,i)=>i<=catalog.lessons.findIndex(v=>v.id===home.positions[l.subject])&&!home.conflicts.includes(l.book))
 const label=scope==='topic'?'已学册次':scope==='unit'?'已学单元':'已学课次'
 const group=(key:string)=>scope==='topic'?key.slice(0,2):scope==='unit'?key.slice(0,4):key
 const options=new Map(lessons.map(l=>[group(l.id),l]))
 function pick(key:string){
   const lesson=options.get(key)?.id||''
   change({lesson,topic:lesson&&lesson[0]===sub?value.topic:lesson?mapped(lesson[0]):''})
 }
 return <div className="ai-grid">
 <label>{label}<select value={group(value.lesson)} onChange={e=>pick(e.target.value)}>
 <option value="">请选择{label}</option>
 {subkeys.map(k=><optgroup key={k} label={subjects[k]}>{Array.from(options.values()).filter(l=>l.subject===k).map(l=><option key={l.id} value={group(l.id)}>{subjects[k]}{l.book[1]==='a'?'上册':'下册'}{scope==='topic'?'':' · '+(scope==='unit'?l.unit:l.title)}</option>)}</optgroup>)}</select></label>
 <label>训练方向<select disabled={!sub} value={value.topic} onChange={e=>change({...value,topic:e.target.value})}>{catalog.training.filter(v=>v.subject===sub).map(v=><option value={v.id} key={v.id}>{v.name}</option>)}</select></label>
 {!lessons.length&&<a className="ai-anchor" href="#parent/progress">先设置课堂进度 →</a>}</div>
}

type Basis=Place&{tables?:number[];title:string;scope:string;lane:string;request:string;skill:string;prompt:string;ref:string;source?:string;index?:number;mode:string;inferred?:boolean;blocked:boolean}
type Forecast={day:string;limit:number;planned:number;blocked:string;available:number;alternatives:number;focus:string[];skills:string[]}

function Generate({catalog,home,route,p}:Props&{p:Profile}){
 const [place,set]=useState<Place>({lesson:'',topic:''})
 const [mode,choose]=useState('mix'),[scope,range]=useState('lesson'),[amount,num]=useState(5)
 const [text,edit]=useState(''),[lane,lanePick]=useState(''),[tables,mark]=useState<number[]>([])
 const [err,error]=useState(''),[busy,wait]=useState(false),[loading,load]=useState(!!route[3])
 const [basis,save]=useState<Basis>(),[day,date]=useState(home.day)
 const [forecast,show]=useState<Forecast>(),[problem,warn]=useState('')
 const [misses,list]=useState<{id:string;lesson:string;skill:string;prompt:string}[]>([])
 const [seed,renew]=useState(identifier)
 const token=useRef(0)
 const kind=route[3],tag=route[4]
 const current=catalog.lessons.find(x=>x.id===place.lesson)
 const topic=catalog.training.find(t=>t.id===place.topic)
 const match=(id:string)=>catalog.lessons.filter(l=>l.subject===id&&l.id<=(home.positions[l.subject]||'')&&!home.conflicts.includes(l.book))
 const query=JSON.stringify({...place,epoch:p.epoch,scope,lane,amount,mode,day,ref:basis?.ref||'',source:basis?.source||'',index:basis?.index??-1,tables,seed})
 function chooseDay(next:string){if(next&&next>=home.day&&next<=offset(home.day,30))date(next)}
 function clear(){
  token.current++;save(undefined);edit('');error('');warn('');load(false);renew(identifier())
 }
 function selection(v:Place){
  if((v.lesson!==place.lesson||v.topic!==place.topic)&&(!basis?.source||place.lesson))clear()
  else error('')
  set(v);lanePick('');mark([])
 }
 async function prepare(params:Record<string,string>,fromTopic=false){
   const n=++token.current
   load(true);error('');warn('');save(undefined)
   try{
    const b=await api<Basis>('parent/tutor/prepare?'+new URLSearchParams(params))
    if(n!==token.current)return
    if(b.blocked&&!b.source){
      set({lesson:'',topic:''});lanePick('');mark([]);edit('')
      error('这课还没学到，或者教材需要核对。请先选择已学课次。');return
    }
    save(b);set({lesson:b.lesson,topic:b.topic})
    edit(b.request||'');range(fromTopic?(route[11]&&route[11]!=='-'?'unit':'topic'):b.scope)
    const t=catalog.training.find(x=>x.id===b.topic)
    lanePick(fromTopic&&t?.lanes.includes(route[7])?route[7]:b.lane||'')
    choose(fromTopic&&['mix','base','deep'].includes(route[8])?route[8]:b.mode||'mix')
    mark(fromTopic&&b.topic==='times'&&route[9]&&route[9]!=='-'?route[9].split(',').map(Number).filter(v=>v>=1&&v<=9):b.tables||[])
    if(b.blocked)error('原作业还没有关联已学课次。请选择课次和训练方向。')
   }catch(e){if(n===token.current)error(message(e))}
   finally{if(n===token.current)load(false)}
 }
 useEffect(()=>{
   api<typeof misses>('mistakes').then(rs=>list(rs.filter((r:any)=>!r.solved&&r.stage!=='ahead'))).catch(()=>{})
   if(!kind)return
   if(kind==='work'){void prepare({work:tag});return}
   if(kind==='lesson'||kind==='topic'){
     chooseDay(route[5]);num(Math.max(1,Math.min(Number(route[6])||5,12)))
     if(kind==='lesson'){void prepare({lesson:tag});return}
     const subject=catalog.training.find(x=>x.id===tag)?.subject
     const book=route[10],unit=route[11]
     const use=subject&&match(subject).filter(x=>(!book||book==='-'||x.book===book)&&(!unit||unit==='-'||x.code.startsWith(unit))).at(-1)
     if(!use){error('请先核对课堂进度，再选择已学范围。');load(false);return}
     void prepare({topic:tag,lesson:use.id},true)
     return
   }
   void prepare({source:kind,index:tag||'-1'})
 },[])
 useEffect(()=>{
  let live=true;show(undefined);warn('')
  if(!place.lesson||!place.topic||loading)return
  const timer=setTimeout(()=>{
   api<Forecast>('parent/tutor/preview',JSON.parse(query)).then(r=>{if(live)show(r)}).catch(e=>{if(live)warn(message(e))})
  },180)
  return()=>{live=false;clearTimeout(timer)}
 },[query,loading])
 const ready=!!forecast&&!busy&&!loading
 const linked=basis?.ref||basis?.source
 const sameBook=place.lesson.slice(0,2)
 const canCloud=p.enabled&&p.caps[flash]?.text
 async function create(cloud:boolean){
  if(!ready)return
  wait(true);error('')
  try{openDoc(await api<Brief>('parent/tutor/generate',{...JSON.parse(query),request:text,cloud}))}
  catch(e){error(message(e));renew(identifier())}finally{wait(false)}
 }
 return <section className="ai-paper ai-generate">
  <div className="ai-space"><h2><PencilLine/>给孩子出一组题</h2><a className="ai-anchor" href="#parent/ai/photos">导入试卷 →</a></div>
  <p className="ai-sub">先看本地题库里有哪些合适的题，再决定是否需要新题。查看范围不会发起云端请求。</p>
  {loading&&<p className="ai-thinking">正在匹配这次练习…</p>}
  {linked&&basis&&<div className="coach-basis">
   <div className="ai-space"><b>{basis.source?'来自家长核对的错题':'根据这次课堂作答'}</b><button className="ai-small" onClick={clear}>清除依据</button></div>
   <p>{basis.skill} · {basis.prompt}</p><small>{basis.inferred?'已根据算式推荐数学范围，请核对课次。':'沿用原题考点，家长可以修改练法。'}</small>
  </div>}
  {misses.length>0&&<label>从待巩固错题开始<select disabled={loading} value={basis?.ref||''} onChange={e=>{if(e.target.value)void prepare({work:e.target.value});else clear()}}>
  <option value="">自己选范围</option>{misses.map(v=><option key={v.id} value={v.id}>{v.skill} · {v.prompt.slice(0,28)}</option>)}</select></label>}
  {!place.lesson&&<div className="ai-tools">{subkeys.map(k=>{
    const l=match(k).at(-1)
    return l&&<button key={k} onClick={()=>prepare({lesson:l.id})}>从{subjects[k]}当前课开始</button>
  })}</div>}
  <Scope value={place} change={selection} catalog={catalog} home={home} scope={scope}/>
  {current&&<div className="coach-scope">{scope==='lesson'?<><b>{current.unit} · {current.title}</b><span>{current.goal}</span></>:<>
    <b>{scope==='unit'?current.unit:'本册已学内容'} · {topic?.name}{lane?' · '+lane:''}</b>
    <span>{tables.length?'练 '+[...tables].sort().join('、')+' 的口诀。':''}本地选题跟随课堂进度，保留题库原课次。</span>
  </>}</div>}
  <div className="ai-grid"><label>选题范围<select value={scope} onChange={e=>range(e.target.value)}><option value="lesson">只练这一课</option><option value="unit">本单元已学内容</option><option value="topic">本册已学专项</option></select></label>
  <label>练习方式<select value={lane} onChange={e=>lanePick(e.target.value)}><option value="">综合练习</option>{topic?.lanes.map(v=><option key={v}>{v}</option>)}</select></label></div>
  {place.topic==='times'&&<div><b>指定口诀</b><div className="ai-tools">{[1,2,3,4,5,6,7,8,9].map(n=><button key={n} aria-pressed={tables.includes(n)} onClick={()=>mark(tables.includes(n)?tables.filter(x=>x!==n):[...tables,n])}>{n}</button>)}</div></div>}
  <div className="ai-grid"><label>题量<select value={amount} onChange={e=>num(+e.target.value)}>{Array.from({length:12},(_,i)=><option value={i+1} key={i}>{i+1} 题</option>)}</select></label>
  <label>难度<select value={mode} onChange={e=>choose(e.target.value)}><option value="base">基础</option><option value="mix">综合</option><option value="deep">挑战</option></select></label></div>
  <label>安排日期<input type="date" min={home.day} max={offset(home.day,30)} value={day} onChange={e=>chooseDay(e.target.value)}/></label>
  {forecast&&<div className="coach-supply" role="status">
   <div className="ai-space"><b>本地可选 {forecast.available} / {amount} 题</b><span>{day===home.day?'今天':day.slice(5)}已安排 {forecast.planned} 项{forecast.limit?' · 计划 '+forecast.limit+' 项':''}</span></div>
   {!!forecast.skills.length&&<p>本组练习　{forecast.skills.join('、')}</p>}
   {!!forecast.focus.length&&<p>优先复习　{forecast.focus.join('、')}</p>}
   {forecast.available<amount&&<small>本地符合条件的题较少，可以少排或调整范围。</small>}
   {!!forecast.limit&&forecast.planned+amount>forecast.limit&&<p className="ai-callout">加上新题可能超出计划。相同任务会合并，家长指定题优先。</p>}
   {forecast.blocked&&<p>{forecast.blocked}</p>}
  </div>}
  {problem&&<p className="ai-callout" role="status">{problem}</p>}
  {sameBook&&<details className="coach-requirement" open={!!linked||undefined}><summary>补充云端出题要求（选填）</summary>
  <label>给云端的出题要求<textarea rows={3} maxLength={160} value={text} onChange={e=>edit(e.target.value)} placeholder="比如，用买文具的情境出两道进位加法。"/></label></details>}
  <p className="ai-sub">云端只生成文字题。会发送已选范围、必要的原题材料、样例、出题要求和近期薄弱点。请勿填写真实姓名。发布前需要家长核对。</p>
  <Alert msg={err}/>
  <div className="buttons"><button className="primary" disabled={!ready||!forecast?.available} onClick={()=>create(false)}>从本地题库选题</button>
  {canCloud?<button className="soft" disabled={!ready||!!forecast?.blocked||!p.remaining} onClick={()=>create(true)}><Sparkles size={19}/>请 DeepSeek 出新题</button>:<a className="line" href="#parent/ai/config">配置云端出题</a>}</div>
 </section>
}

function Analyze({doc,p,reload}:{doc:Doc;p:Profile;reload:()=>void}){
 const [editing,edit]=useState(false),[count,amount]=useState(doc.data.expected||0)
 const [nums,number]=useState(doc.data.numbers?.join(' ')||'')
 const [ok,consent]=useState(false),[err,error]=useState(''),[busy,wait]=useState(false)
 const paper=doc.kind==='paper'
 const [model,which]=useState(paper?m4:flash)
 async function start(){
  wait(true);error('')
  try{
    await api('parent/tutor/analyze',{id:doc.id,version:doc.version,epoch:p.epoch,model,expected:count,numbers:nums,consent:ok})
    reload()
  }catch(e){error(message(e))}finally{wait(false)}
 }
 if(!doc.picture)return <section className="ai-paper"><p>暂存图片已清除。请重新选择图片。</p><a className="ai-anchor" href="#parent/ai/photos">重新选图</a></section>
 return <div className="ai-split">
  <section className="ai-paper">{editing?<PhotoPad epoch={p.epoch} kind={paper?'paper':'photo'} done={reload} existing={doc.id} version={doc.version}/>:<Original doc={doc}/>}
  <button className="ai-small" onClick={()=>{edit(!editing);consent(false)}}><PencilLine size={17}/>{editing?'放弃本次修改':'裁剪或遮住个人信息'}</button>
  </section>
  <section className="ai-paper">
  <h2>先确认，再发送</h2>
  <p className="ai-sub">{paper?'保留题号、所有选项、题图与阅读材料。':'系统先转录实写，再独立解题。每道题都可对照图片修改。'}</p>
  <label>这一页有几道小题<input type="number" value={count||''} min={1} max={50} placeholder="逐小题数，最多 50 题" onChange={e=>amount(+e.target.value)}/></label>
  <label>题号清单（选填）<input value={nums} maxLength={500} placeholder="例如 1.1 1.2 2 3.1" onChange={e=>number(e.target.value)}/></label>
  <label>本次使用的模型<select value={model} onChange={e=>{which(e.target.value);consent(false)}}>{models.map(m=><option key={m} value={m}>{modelName(m)}{(m===m4)===paper?' · 推荐':''}</option>)}</select></label>
  <label className="ai-switch"><input type="checkbox" checked={ok} onChange={e=>consent(e.target.checked)}/><span>已检查原图并遮住姓名、学校等信息，同意通过 OpenDesign 发给所选模型。<small>有缺题时可自动补一次。独立解题按每 10 题一组调用，均计入用量。</small></span></label>
  {p.photos&&p.caps[model]?.image?<button className="primary" onClick={start} disabled={!ok||editing||count<1||count>50||busy||!p.remaining}>确认发送本页 <ArrowRight size={18}/></button>:<a href="#parent/ai/config" className="line">检查图片权限与模型能力</a>}
  <Alert msg={err}/>
  </section></div>
}

function Original({doc}:{doc:Doc}){
 const [src,set]=useState(''),[err,warn]=useState('')
 const [zoom,big]=useState(false)
 useEffect(()=>{
  let url='',mounted=true
  api<Blob>('parent/tutor/image/'+doc.id).then(b=>{if(mounted){url=URL.createObjectURL(b);set(url)}}).catch(e=>warn(message(e)))
  return()=>{mounted=false;URL.revokeObjectURL(url)}
 },[doc.id,doc.version])
 return <div><div className="ai-space"><b>本机暂存图</b><button className="ai-small" onClick={()=>big(!zoom)}>{zoom?'适合宽度':'放大核对'}</button></div>
 {src?<div className={'ai-original'+(zoom?' zoom':'')}><img src={src} alt="家长核对用的作业原图"/></div>:err?<Alert msg={err}/>:<Loading/>}</div>
}


function blank(num:number):Row{return {num:String(num),prompt:'',kind:'open',body:'',options:[],answer:'',why:'',hints:[],deep:false,tag:'',flag:'',src:'',points:'',figure:'',read:'',review:'',decision:'待核'}}
function Editor({doc,p,catalog,home,reload}:{doc:Doc;p:Profile;catalog:Catalog;home:Home;reload:()=>void}){
 const d=doc.data,judge=doc.kind==='judge',photo=doc.kind==='photo',grade=judge||photo
 const [items,set]=useState(d.items),[day,date]=useState(d.day&&d.day>=home.day?d.day:home.day)
 const [place,select]=useState<Place>({lesson:d.lesson||'',topic:d.topic||(d.lesson?mapped(d.lesson[0]):'')})
 const [checked,check]=useState(false),[full,complete]=useState(false)
 const [err,error]=useState(''),[busy,wait]=useState(false),[saved,note]=useState('')
 const [alt,change]=useState(d.alternatives||[])
 const [editing,edit]=useState(!['reviewed','published'].includes(doc.state))
 const [retry,again]=useState(false)
 const ref=useRef<HTMLDivElement>(null)
 function candidate(i:number){
   const unique=alt.filter(a=>!items.some(x=>a.src&&a.src===x.src||x.prompt===a.prompt&&x.body===a.body&&x.figure===a.figure))
   return unique.find(a=>a.tag===items[i].tag&&a.deep===items[i].deep)||unique.find(a=>a.deep===items[i].deep)||unique[0]
 }
 function update(next:Row[]){set(next);check(false);note('');error('')}
 function replace(i:number,patch:Partial<Row>){
   const a=[...items];a[i]={...a[i],...patch};update(a)
 }
 function shift(i:number){
   const next=candidate(i)
   if(!next)return
   change([...alt.filter(v=>v!==next),items[i]]);replace(i,{...next,num:items[i].num})
 }
 async function save(publish:boolean,action?:'accept'|'retry',num?:string){
  wait(true);error('')
  const fields=Object.keys(blank(1))
  const values=items.map(v=>Object.fromEntries(Object.entries(v).filter(([key])=>fields.includes(key))))
  try{
   await api<Brief>('parent/tutor/'+(publish?'publish':'edit'),{id:doc.id,version:doc.version,epoch:p.epoch,...place,day,items:values,checked:checked||!!action,complete:full||!!action,accept:action==='accept'?[num]:[],retry:action==='retry'?[num]:[]})
   reload()
   window.scrollTo(0,0)
  }catch(e){error(message(e))}finally{wait(false)}
 }
 const reviewed=items.filter(v=>v.review).length
 const live=items.filter(v=>v.review!=='略')
 const insert=(i:number)=>{const a=[...items];a.splice(i,0,blank(a.length+1));update(a)}
 if(!editing)return <div className="ai-paper">
  <div className="ai-space"><h2>{doc.state==='published'?(doc.cancelled?'已取消安排 · ':'已布置 · ')+d.day:'已核对 · '+items.filter(r=>r.review==='错'&&!r.fixed).length+' 道待订正'}</h2>
   {grade?<button className="line" onClick={()=>edit(true)}>更正判定</button>:<a className="ai-anchor" href={'#parent/tasks/'+d.day}>查看安排</a>}</div>
  <Alert msg={err}/>
  {items.some(x=>x.needsReview)&&<p className="ai-callout">孩子提交了新的订正。请对照下方作答逐项确认。</p>}
  {grade&&items.some(v=>v.review==='错')&&<a className="soft" href={'#parent/ai/new/'+doc.id}>按这些难点出题</a>}
  {items.map((v,i)=><article className="ai-summary" key={i}><small>{v.num}　{v.tag} {v.review==='略'?' · 略过':v.fixed?' · 已订正 '+v.fixed:v.due?' · 下次复习 '+v.due:''}</small><h3>{v.prompt}</h3>
   {v.body&&<p>{v.body}</p>}{v.options.length>0&&<p>{v.options.join('　 /　 ')}</p>}
   {grade&&<p>实写　{v.read||'留白'}　建议 {v.decision}　家长确认 <b>{v.review}</b></p>}
   <p>参考　{v.answer}　{v.why}</p>
   {v.attempts?.map((a,j)=><p key={j} className="ai-sub">{a.day} 订正　{a.text} {a.parent?'· 家长确认'+a.parent:''}</p>)}
   {v.needsReview&&<div className="coach-basis"><b>请核对这次订正</b><p>{v.attempts?.at(-1)?.text}</p>
    <div className="buttons"><button disabled={busy} className="primary" onClick={()=>save(true,'accept',v.num)}>订正通过</button>
    <button disabled={busy} className="line" onClick={()=>save(true,'retry',v.num)}>还要练练</button></div></div>}
   {v.review==='错'&&<a className="ai-anchor" href={'#parent/ai/new/'+doc.id+'/'+i}>只练这个难点 →</a>}</article>)}
 </div>
 if(retry)return <><button className="line" onClick={()=>again(false)}>返回当前结果</button><p className="ai-callout">重新提交会替换当前识别结果。请先确认是否需要保留修改。</p><Analyze doc={doc} p={p} reload={reload}/></>
 return <div className={doc.picture?'ai-split':'ai-editor'}>
 {doc.picture&&<section className="ai-paper ai-sticky"><Original doc={doc}/><button className="ai-small" onClick={()=>again(true)}><RotateCcw size={16}/>重新提交或换模型</button></section>}
 <div className="ai-column" ref={ref}>
 <section className="ai-paper">
  <div className="ai-space"><h2>{grade?'逐题核对':'预览与编辑'}</h2><span className="ai-tag">{grade?'已核对 '+reviewed+' / '+items.length:live.length+' 题入选'}</span></div>
  <p className="ai-sub">{grade?'逐题选择家长判定。错答会加入作业夹与错题本，未核对前不影响成绩。':'请核对所有选项、答案和评分要点。缺少图片或录音时可补充题干或略过。'}</p>
  {d.expected&&d.expected!==items.length&&<p className="ai-callout">需要 {d.expected} 题，现有 {items.length} 题。{doc.kind==='generate'?'可以少排，不自动降低难度。':'请补齐或合并。'}</p>}
  {photo&&<p className="ai-sub">可关联已学课次。数学计算题可按进位、退位或口诀匹配同类题。</p>}
  {doc.kind!=='generate'&&!judge&&<Scope value={place} change={select} catalog={catalog} home={home}/>}
  {!grade&&<label>安排日期<input type="date" value={day} min={home.day} max={offset(home.day,30)} onChange={e=>date(e.target.value)}/></label>}
  {doc.kind==='generate'&&<><div className="coach-scope"><b>{modelName(doc.model)} · {d.config?.lane||'综合练习'}</b>
     <span>{d.config?.ref||d.config?.source?'按选中的错题或作答出题':'按已学范围选题'}{d.focus?.length?'　·　'+d.focus.join('、'):''}</span></div>
     <a className="ai-anchor" href="#parent/ai/new">重新选择范围</a></>}
 </section>
 {items.map((v,i)=>{
   const patch=(u:Partial<Row>)=>replace(i,u)
   const remove=()=>update(items.filter((_,j)=>j!==i))
   const next=items[i+1]
   return <section className={'ai-paper ai-q'+(v.review==='略'?' muted':'')} key={i}>
   <div className="ai-space"><b>第 {i+1} 项 {v.tag&&' · '+v.tag}</b>{!judge&&<div className="ai-tiny">
    {!!candidate(i)&&<button className="ai-small" onClick={()=>shift(i)}>换题</button>}
    <button aria-label={'删除第'+(i+1)+'项'} className="ai-small" onClick={remove}><Trash2 size={17}/></button></div>}</div>
    {doc.kind==='generate'&&v.figure?.startsWith('题库原件')?<div className="coach-original-card">
      <small>{v.figure}</small><h3>{v.prompt}</h3>
      {v.body&&<p>{v.body}</p>}{v.options.length>0&&<p>{v.options.join('　/　')}</p>}
      <p>参考　{v.answer}</p>{v.why!==v.answer&&<p>依据　{v.why}</p>}
      <div className="ai-space"><small>按原题保留素材与答题方式</small>
      <label className="check"><input type="checkbox" checked={v.review==='略'} onChange={e=>patch({review:e.target.checked?'略':''})}/>略过本题</label></div>
    </div>:<>
    {v.flag&&<div className="ai-callout">{v.flag}{!grade&&<button className="ai-small" onClick={()=>patch({flag:''})}>已修正，清除标记</button>}</div>}
    {judge?<h3>{v.prompt}</h3>:<div className="ai-q-head"><label>题号<input maxLength={32} value={v.num} onChange={e=>patch({num:e.target.value})}/></label>
    <label>题目<textarea rows={2} maxLength={500} value={v.prompt} onChange={e=>patch({prompt:e.target.value})}/></label></div>}
    {grade?<><div className="ai-grid"><label>孩子实写<input value={v.read} disabled={judge} onChange={e=>patch({read:e.target.value,review:''})}/></label>
    <label>参考答案<input value={v.answer} onChange={e=>patch({answer:e.target.value,review:''})}/></label></div>
    {v.options.length>0&&<p>{v.options.join('　/　')}</p>}<p className="ai-sub">批改建议 · {v.decision}　{v.why}</p>
    <div className="ai-tools">{['对','错','空','略'].map((mark,k)=><button key={mark} aria-pressed={v.review===mark} onClick={()=>patch({review:mark})}>{['正确','再练','留白','略过'][k]}</button>)}</div></>:
    <><div className="ai-grid"><label>题型<select value={v.kind} onChange={e=>patch({kind:e.target.value as Row['kind']})}>
    <option value="choice">单选</option><option value="number">填数字</option><option value="open">开放表达</option></select></label>
    <label>知识点<input value={v.tag} maxLength={50} onChange={e=>patch({tag:e.target.value,src:''})}/></label></div>
    {v.kind==='choice'&&<label>选项 · 每行一项<textarea rows={Math.min(8,Math.max(3,v.options.length))} value={v.options.join('\n')} onChange={e=>patch({options:e.target.value.split('\n')})}/></label>}
    <label>参考答案{v.kind==='choice'?' · 填选项原文':''}<input value={v.answer} maxLength={500} onChange={e=>patch({answer:e.target.value})}/></label>
    <label>解法或评分依据<textarea rows={2} value={v.why} maxLength={900} onChange={e=>patch({why:e.target.value})}/></label>
    <div className="ai-space"><label className="check"><input type="checkbox" checked={v.deep} onChange={e=>patch({deep:e.target.checked})}/>挑战题</label>
    <label className="check"><input type="checkbox" checked={v.review==='略'} onChange={e=>patch({review:e.target.checked?'略':''})}/>略过本题</label></div></>}
    {!judge&&<details open={v.body||v.figure?true:undefined}><summary>材料、图示和提示</summary>
      <label>题干或阅读材料<textarea value={v.body} rows={3} onChange={e=>patch({body:e.target.value})}/></label>
      <label>图示信息<input value={v.figure} maxLength={300} onChange={e=>patch({figure:e.target.value})}/></label>
      {!grade&&<><label>分值<input value={v.points} onChange={e=>patch({points:e.target.value})}/></label>
       {[0,1].map(index=><label key={index}>第 {index+1} 步提示<input value={v.hints[index]||''} onChange={e=>{const h=[v.hints[0]||'',v.hints[1]||''];h[index]=e.target.value;patch({hints:h})}}/></label>)}</>}
    </details>}
    {!judge&&<div className="ai-tools"><button onClick={()=>insert(i+1)}>拆分并补题</button>{next&&!next.figure?.startsWith('题库原件')&&<button onClick={()=>{const a=[...items];a.splice(i,2,{...v,prompt:v.prompt+' '+next.prompt,body:[v.body,next.body].filter(Boolean).join('\n'),options:[...v.options,...next.options],flag:'请检查合并后的内容',review:''});update(a)}}>合并下一项</button>}
    {i>0&&<button onClick={()=>{const a=[...items];a[i]=a[i-1];a[i-1]=v;update(a)}}>上移</button>}</div>}</>}
   </section>
 })}
 <section className="ai-paper">
 {!judge&&<button className="line" onClick={()=>insert(items.length)}><Plus size={18}/>补一题</button>}
 {(photo||doc.kind==='paper')&&<label className="ai-switch"><input type="checkbox" checked={full} onChange={e=>complete(e.target.checked)}/>题号、材料与原图一致，末题完整{!photo&&'，已排除作答过的题'}</label>}
 <label className="ai-switch"><input type="checkbox" checked={checked} onChange={e=>check(e.target.checked)}/>{grade?'已核对实写和判定':'已确认所选题目的范围、难度、答案及依据'}</label>
 <p className="ai-sub">{doc.picture?'确认后将清除本机暂存图片。':''}{!grade?'选中的每项都作为家长指定任务，优先安排。':''}</p>
 <Alert msg={err}/>{saved&&<p>{saved}</p>}
 <div className="buttons">
 {doc.state!=='reviewed'&&!judge&&<button className="line" disabled={busy} onClick={()=>save(false)}>保存草稿</button>}
 <button className="primary" disabled={busy||!checked} onClick={()=>save(true)}><Check size={18}/>{grade?'确认判定':'发布练习'}</button></div></section>
 </div></div>
}

function RecordView({route,p,refresh,catalog,home}:Props&{p:Profile;refresh:()=>void}){
 const [d,set]=useState<Doc>(),[err,error]=useState(''),[remove,ask]=useState(false)
 const key=route[3]
 function load(){api<Doc>('parent/tutor/doc/'+key).then(r=>{set(r);error('')}).catch(e=>error(message(e)))}
 function reload(){load();refresh()}
 useEffect(load,[key])
 useEffect(()=>{if(d?.state==='working'){const t=setInterval(load,1800);return()=>clearInterval(t)}},[d?.state])
 if(!d)return err?<Alert msg={err}/>:<Loading/>
 const item=d
 async function discard(){
  try{await api('parent/tutor/discard',{epoch:p.epoch,id:item.id,version:item.version});go('parent/ai')}
  catch(e){error(message(e))}
 }
 return <div>
 <div className="ai-space"><a className="ai-small" href="#parent/ai"><ArrowLeft size={18}/>回到待核对</a><span className="ai-tag">{kindName[d.kind]} · {d.cancelled?'已取消':stageName[d.state]}</span></div>
 <h2 className="ai-title">{d.data.title}</h2>
 {d.data.config?.source&&<a className="ai-anchor" href={'#parent/ai/doc/'+d.data.config.source}>查看出题依据 →</a>}
 {d.data.note&&<p className="ai-callout">{d.data.note}</p>}
 {d.data.tip&&<p className="ai-reply">{d.data.decision}　{d.data.tip}</p>}
 {!!d.guidance?.length&&<details className="ai-paper"><summary>查看孩子用过的提示和讲解</summary>{d.guidance.map((v,i)=><p key={i}>{v.num?'第 '+v.num+' 题 · ':''}第 {v.level} 步　{v.tip}</p>)}</details>}
 {d.state==='working'?<section className="ai-paper"><p role="status" className="ai-thinking">{modelName(d.model)} 正在处理，关闭页面也可继续。请保持家庭主机开启。</p></section>:
 (d.state==='waiting'||d.state==='failed')&&(d.kind==='photo'||d.kind==='paper')?<Analyze doc={d} p={p} reload={reload} key={d.version}/>:
 d.state==='failed'?<p>本次没有计分。请回到原入口重试。</p>:
 d.kind==='audit'?<section className="ai-paper"><h2>逐题对照</h2>{d.data.samples?.map(v=><article key={v.num} className="ai-summary"><small>第 {v.num} 题 · {v.ok?'可核查':'请重点检查'}</small><h3>{v.prompt}</h3>{v.read&&<p>作答　{v.read}</p>}{v.rubric&&<p>标准　{v.rubric}</p>}{v.expected&&<p>核对项　{v.expected}</p>}<p>模型　{v.actual||'未返回'}　{v.reason}</p></article>)}</section>:
 d.kind==='explain'||d.data.ahead||d.state==='superseded'?<p className="ai-sub">本次作答　{d.data.answer||'未填写'}　{d.data.ahead?'提前挑战单独记录。':''}</p>:
 <Editor key={d.version} doc={d} catalog={catalog} home={home} p={p} reload={reload}/>}
 <Alert msg={err}/>
 {!['published','reviewed'].includes(d.state)&&<div className="ai-space"><button className="ai-small ai-red" onClick={()=>ask(!remove)}>{remove?'取消删除':'移除这条记录'}</button>{remove&&<button className="danger" onClick={discard}>确认删除{d.picture?'及图片':''}</button>}</div>}
 </div>
}

