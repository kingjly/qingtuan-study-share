import {useState,useEffect,useRef,type FormEvent} from 'react'
import {Laptop, Smartphone, Wifi, RefreshCw, Power, ShieldCheck, HardDriveDownload, Check, KeyRound, FileUp, Copy, ChevronRight, MonitorSmartphone, CircleCheck} from 'lucide-react'
import {type Gate,message,go} from './model'
import {api,pending} from './api'
import {Alert,Loading} from './ui'
import './settings.css'
import './voice-network.css'

type Interface={label:string;address:string;prefix:number;private:boolean}
type VoiceRequest={enabled:boolean;address?:string;port?:number;remember?:boolean;renew?:boolean}
type VoiceStatus={enabled:boolean;port:number;remember:boolean;canRemember:boolean;error?:string;url?:string;qr?:string[];fingerprint?:string;title?:string;expires?:number}
type Network={choices:Interface[];address:string;port:number;preferred?:number;error?:string;canStop:boolean;url?:string;qr?:string[];folder?:string;localURL?:string;remember?:boolean;voice?:VoiceStatus}
type Device={id:string;state:'ok'|'pending';label:string;pin:string;seen:number;created:number;secure?:number}

function Address({url}:{url:string}){
 const [txt,update]=useState('复制地址')
 const ref=useRef<HTMLInputElement>(null)
 async function copy(){
  try{await navigator.clipboard.writeText(url);update('已复制')}
  catch{ref.current?.focus();ref.current?.select();update('请手动复制')}
 }
 return <div className="copy-row">
  <input ref={ref} readOnly onFocus={e=>e.target.select()} value={url} aria-label="访问地址"/>
  <button className="line" onClick={copy}><Copy size={17}/>{txt}</button>
 </div>
}
function Code({matrix,label="家庭访问地址二维码"}:{matrix:string[];label?:string}){
 const n=matrix.length
 const d=matrix.map((row,y)=>Array.from(row).map((bit,x)=>bit==='1'?'M'+x+' '+y+'h1v1h-1z':'').join('')).join('')
 return <svg className="home-qr" style={{width:n*6,maxWidth:'100%'}} shapeRendering="crispEdges" role="img" aria-label={label} viewBox={'0 0 '+n+' '+n}>
  <rect width={n} height={n} fill="white"/><path d={d} fill="#102f27"/>
 </svg>
}
function VoiceNetwork({voice,net,busy,submit}:{voice:VoiceStatus;net:Network;busy:boolean;submit:(command:VoiceRequest)=>void}){
 const [port,edit]=useState(String(voice.port))
 const [renew,replace]=useState(false), [remember,keep]=useState(voice.remember)
 const [downloading,wait]=useState(false),[err,fail]=useState(''),[closing,confirm]=useState(false)
 const portOK=/^[0-9]{4,5}$/.test(port)&&Number(port)>=1024&&Number(port)<=65535&&Number(port)!==net.port
 async function download(){
   if(downloading)return
   wait(true);fail('')
   try{
     const certificate=await api<{der:string;fingerprint:string}>('parent/network/voice/certificate')
     if(!voice.fingerprint||certificate.fingerprint!==voice.fingerprint)throw Error('证书已经变化，请先刷新网络。')
     const der=Uint8Array.from(atob(certificate.der),c=>c.charCodeAt(0))
     const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',der))
     if(Array.from(hash,b=>b.toString(16).padStart(2,'0')).join('').toUpperCase()!==certificate.fingerprint)throw Error('证书指纹不一致，请重新下载。')
     const a=document.createElement('a')
     a.download='Qingtuan-Home-'+certificate.fingerprint.slice(0,10)+'.cer'
     a.href=URL.createObjectURL(new Blob([der],{type:'application/pkix-cert'}))
     document.body.appendChild(a);a.click();a.remove()
     window.setTimeout(()=>URL.revokeObjectURL(a.href),30000)
   }catch(e){fail(message(e))}finally{wait(false)}
 }
 return <div className="voice-network">
   <div className="between"><h3><ShieldCheck size={21}/>语音安全入口</h3>
    <span className="local-tag">{voice.enabled?'HTTPS 已开启':'按需开启'}</span></div>
   <Alert msg={voice.error||''}/>
   {voice.enabled&&voice.url&&voice.qr?<><p>原家庭地址仍可用。手机或平板用下方安全地址，首次需要安装证书并单独配对。</p>
    <div className="voice-trust">
      <b>1　由家长核对并安装家庭证书</b>
      <p>在主机下载公开证书，用数据线等可信方式传到孩子的设备。根证书会影响整台设备的信任设置。核对来源、名称与 SHA-256 指纹后再安装，无法确认时请用原地址。</p>
      <button className="line" disabled={downloading||busy} onClick={download}><HardDriveDownload size={18}/>{downloading?'核对中…':'下载家庭证书'}</button>
      <p>{voice.title}　{voice.expires&&<>有效期至 {new Date(voice.expires*1000).toLocaleDateString('zh-CN')}</>}</p>
      <code>{voice.fingerprint?.match(/.{1,4}/g)?.join(' ')}</code>
      <Alert msg={err}/>
      <details><summary>手机和平板怎样安装或移除</summary>
       <p>iPhone / iPad 在“设置”安装已核对的描述文件，再到“通用 → 关于本机 → 证书信任设置”，只信任上方名称。停用后可在“通用 → VPN 与设备管理”移除对应描述文件。</p>
       <p>安卓在设置中搜索“安装证书”，选择 CA 证书。卸载时从用户凭据中只移除这张证书。各品牌的菜单和浏览器支持可能不同。</p>
       <p>如设备不允许安装、浏览器仍警告或证书已到期，请继续用原地址和键盘听写。不要跳过安全警告。</p>
      </details>
    </div>
    <div className="pair-area">
      <Code matrix={voice.qr} label="语音安全入口二维码"/>
      <div><b>2　扫码进入并核对配对码</b>
       <Address url={voice.url} key={voice.url}/>
       <p>核对新出现的 6 位数字和“语音入口”标记，再授权。按住说话时需同意浏览器使用麦克风。云端转写由家长另行开启。</p>
       <small>{voice.remember?'已记住语音入口，回家后随家庭访问恢复。':'仅本次开启，离开家庭网络或重启后关闭。'}</small>
      </div>
    </div>
   </>:<>
    <p>需要在网页里按住说话时，可在当前家庭网络增加一个 HTTPS 地址。保留普通入口和原二维码，原地址可用键盘听写。</p>
    <details>
     <summary>设置语音入口</summary>
     <p>需要家长在每台设备上信任本机生成的家庭根证书，再单独配对。电脑不会自动安装证书、修改网络或防火墙。</p>
     <label className="voice-port">独立端口<input inputMode="numeric" maxLength={5} value={port} onChange={e=>edit(e.target.value)}/></label>
     {!portOK&&<p className="alert">请填写 1024 至 65535 之间的端口，避开 {net.port}。</p>}
     {voice.canRemember&&<label className="check"><input type="checkbox" checked={remember} onChange={e=>keep(e.target.checked)}/>下次在此家庭网络和地址自动开启语音入口</label>}
     <label className="check"><input type="checkbox" checked={renew} onChange={e=>replace(e.target.checked)}/>更换现有证书（仅到期、丢失或需重新配置时勾选）</label>
     {renew&&<p>请在各设备上移除旧证书，安装新证书并重新核对指纹。</p>}
     <button className="primary" disabled={busy||!portOK} onClick={()=>submit({address:net.address,enabled:true,port:Number(port),remember:voice.canRemember&&remember,renew})}>开启语音入口</button>
    </details>
   </>}
   {(voice.enabled||voice.remember)&&(!closing?<button className="line" disabled={busy} onClick={()=>confirm(true)}>{voice.enabled?'关闭语音入口':'取消自动开启语音入口'}</button>:
     <div className="question-confirm"><p>语音入口将断开，原家庭访问保持开启。请先保存作答。长期停用时，也请在各设备上移除对应证书。</p><div className="buttons">
       <button className="line" onClick={()=>confirm(false)}>返回</button>
       <button className="danger" disabled={busy} onClick={()=>submit({enabled:false})}>确认关闭语音入口</button>
     </div></div>)}
 </div>
}
function Connection({onNetwork}:{onNetwork:(n:Network)=>void}){
 const [net,setNet]=useState<Network>()
 const [selected,choose]=useState(''),[remember,keep]=useState(false)
 const [busy,wait]=useState(false),[err,fail]=useState('')
 const [closing,confirm]=useState(false)
 const editing=useRef(false)
 const op=useRef(false)
 async function load(address?:string,auto=false,voice?:VoiceRequest){
  if(op.current)return
  op.current=true
  if(!auto){wait(true);fail('')}
  try{
   const n=voice?await api<Network>('parent/network/voice',voice):await api<Network>('parent/network',address===undefined?undefined:{address,remember:!!address&&remember})
   setNet(n);onNetwork(n)
   if(!auto||!editing.current){
     choose(n.address||n.choices.find(c=>c.private)?.address||'')
     keep(!!n.remember)
   }
   if(address!==undefined){confirm(false);editing.current=false}
  }catch(e){if(!auto)fail(message(e))}
  finally{if(!auto)wait(false);op.current=false}
 }
 useEffect(()=>{
  void load()
  const timer=setInterval(()=>{if(!document.hidden)void load(undefined,true)},5000)
  return ()=>clearInterval(timer)
 },[])
 const options=net?.choices.filter(n=>n.private)||[]
 const active=!!net?.address
 const conflict=!!net?.preferred&&net.preferred!==net.port
 return <section className="parent-panel connect">
  <div className="between">
    <h2><MonitorSmartphone size={24}/>家庭连接</h2>
    <button className="line" disabled={busy} onClick={()=>void load()}><RefreshCw size={17}/>刷新网络</button>
  </div>
  <Alert msg={err}/>
  {!net&&!err&&<Loading/>}
  {net&&<>
   {conflict&&<p className="alert">原端口 {net.preferred} 被占用。本次已自动改用 {net.port}，请使用这里的新地址。</p>}
   <div className="host-line"><Laptop size={20}/><b>本机</b><span>{net.localURL||window.location.origin}</span>
      <span className="local-tag" role="status">{active?'家庭访问已开启':net.remember?'家庭访问已暂停':'仅在这台电脑上使用'}</span></div>
   <Alert msg={net.error||''}/>
   {active&&net.url&&net.qr?.length?<div className="pair-area">
     <Code matrix={net.qr}/>
     <div><h3>平板和手机扫这里</h3>
       <p>连接同一家庭网络，用浏览器打开地址。首次连接请在下方核对 6 位配对码。</p>
       <Address url={net.url} key={net.url}/>
       <small>二维码中只有网址。电脑需保持开机，学堂需保持运行。</small>
     </div>
   </div>:net.remember?<div className="network-help">
     <b>等待连接已记住的家庭网络</b>
     <p>现在只有这台电脑可以使用。保持学堂运行，回到原来的专用网络和地址后会自动恢复，离开后自动关闭。</p>
     <small>想更换家庭网络，请先取消记住网络，再在家里重新选择。</small>
   </div>:net.canStop&&<>
    <h3>让平板和手机也能用</h3>
    {!options.length&&<div className="network-help">
      <b>{net.choices.length?'当前网络未标为专用':'未找到可用的家庭专用网络'}</b>
      <p>在可信的家中网络，打开 Windows 设置 → 网络和 Internet → 当前 Wi-Fi 或以太网的属性。确认网络配置文件是否为“专用”，然后在这里刷新网络。</p>
      <small>公用 Wi-Fi 请保持本机使用。学堂不会修改 Windows 设置。</small>
    </div>}
   </>}
   {net.canStop&&<>
    {options.length>0&&!active&&!net.remember&&<div className="local-choice">
      <label>选择可信的家庭专用网络
       <select value={selected} onChange={e=>{editing.current=true;choose(e.target.value)}}>
       {options.map(c=><option key={c.address} value={c.address}>{c.label} · {c.address}/{c.prefix}</option>)}
       </select>
      </label>
      <label className="check"><input type="checkbox" checked={remember} onChange={e=>{editing.current=true;keep(e.target.checked)}}/>记住家庭网络，回家自动开启，离家自动关闭</label>
      <p className="muted">同一子网内通过 HTTP 连接。只在家里开启，家长口令请单独设置，不要与其他账号共用。</p>
      <button className="primary" disabled={busy||!options.some(o=>o.address===selected)} onClick={()=>void load(selected)}><Wifi size={20}/>开启家庭访问</button>
    </div>}
    {(active||net.remember)&&<div className="between share-actions">
      <span className="muted">{net.remember?'已记住家庭网络和地址，离家自动关闭，回家自动恢复':'仅本次开启，离开家庭网络或重启后关闭'}</span>
      {!closing?<button className="line" onClick={()=>confirm(true)}>{active?'关闭家庭访问':'取消记住网络'}</button>:
       <div className="question-confirm"><p>{net.remember?'将取消自动恢复。':''}{active?'将断开其他设备，请先确认孩子的答案已保存。':''}配对和学习记录会保留。</p>
        <div className="buttons"><button className="line" onClick={()=>confirm(false)}>返回</button>
        <button className="danger" disabled={busy} onClick={()=>void load('')}>确认关闭</button></div></div>}
    </div>}
    {net.voice&&active&&<VoiceNetwork key={net.address+'-'+net.voice.enabled+'-'+net.voice.remember+'-'+net.voice.fingerprint} voice={net.voice} net={net} busy={busy} submit={v=>void load(undefined,false,v)}/>}
    <details><summary>连不上时怎么检查</summary>
      <p>两台设备要连接同一个家庭网络。避开访客 Wi-Fi，确认电脑没有休眠。换过网络后，请重新查看这里的地址。</p>
      <p>如果出现 Windows 防火墙询问，只在确认程序与来源后允许青团学堂通过专用网络。保持防火墙开启，勿配置公网映射。</p>
      <p>若当前应用在微信等内置页面打开，请复制地址到平板或手机常用的浏览器，固定使用同一个浏览器。</p>
    </details>
   </>}
  </>}
 </section>
}
function DeviceItem({item,act,busy}:{item:Device;act:(d:Device,allow:boolean,name:string)=>void;busy:boolean}){
 const [name,edit]=useState(item.label)
 const [confirm,ask]=useState(false)
 const pairing=item.state==='pending'
 return <div className="device-row">
   <div className="device-name"><Smartphone size={22}/><b>{pairing?'核对配对码':item.label}</b>
    {!!item.secure&&<span className="local-tag">语音入口</span>}
    {pairing?<strong className="pair-digits">{item.pin}</strong>:
     <small>最近连接 {new Date(item.seen*1000).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false,timeZone:'Asia/Shanghai'})}</small>}
   </div>
   {pairing?<div className="device-approve"><label>备注名<input value={name} maxLength={20} onChange={e=>edit(e.target.value)} placeholder="如 书桌平板"/></label>
     <button className="line" disabled={busy} onClick={()=>act(item,false,'')}>拒绝</button>
     <button className="primary" disabled={busy} onClick={()=>act(item,true,name)}><Check size={19}/>确认这台设备</button>
   </div>:confirm?<div className="buttons">
    <button className="line" onClick={()=>ask(false)}>返回</button>
    <button className="danger" disabled={busy} onClick={()=>act(item,false,'')}>确认撤销</button>
   </div>:<button className="line" onClick={()=>ask(true)}>撤销授权</button>}
 </div>
}
function Devices({online}:{online:boolean}){
 const [list,set]=useState<Device[]>([]),[msg,tell]=useState(''),[err,fail]=useState('')
 const [busy,wait]=useState(false)
 const generation=useRef(0)
 async function load(){
  const i=++generation.current
  try{
    const result=await api<Device[]>('parent/devices')
    if(generation.current===i)set(result)
  }catch(e){fail(message(e))}
 }
 useEffect(()=>{
  void load()
  const timer=setInterval(()=>{if(online&&!document.hidden)void load()},3500)
  return ()=>clearInterval(timer)
 },[online])
 async function change(item:Device,allow:boolean,label:string){
  wait(true);tell('');fail('')
  try{
   await api('parent/devices',{id:item.id,allow,label})
   tell(allow?'已确认，请在新设备进入学堂。':item.state==='pending'?'已拒绝这次申请。':'已撤销授权，再次使用需重新配对。')
   await load()
  }catch(e){fail(message(e))}finally{wait(false)}
 }
 const pending=list.filter(d=>d.state==='pending')
 return <section className="parent-panel devices">
  <div className="between"><h2><ShieldCheck size={23}/>家庭设备</h2>
   <button className="line" onClick={()=>void load()}><RefreshCw size={17}/>刷新列表</button>
  </div>
  <p className="muted">{pending.length?'确认两边数字相同后再允许。配对申请 10 分钟有效。':'已确认的设备可以学习。进入家长中心仍需家长口令。'}</p>
  <Alert msg={err}/>
  {msg&&<p className="saved" role="status"><CircleCheck size={19}/>{msg}</p>}
  {!list.length?<div className="no-devices">还没有其他家庭设备</div>:
    [...pending,...list.filter(d=>d.state==='ok')].map(d=><DeviceItem key={d.id} item={d} act={change} busy={busy}/>)}
 </section>
}

function Backups({net,day,reload}:{net?:Network;day:string;reload:()=>void}){
 const [file,pick]=useState<File>()
 const [ok,agree]=useState(false)
 const [busy,wait]=useState(''),[err,fail]=useState(''),[msg,tell]=useState('')
 const picker=useRef<HTMLInputElement>(null)
 async function download(){
  wait('save');fail('');tell('')
  try{
    const blob=await api<Blob>('parent/backup')
    const link=document.createElement('a')
    link.href=URL.createObjectURL(blob)
    link.download='Qingtuan-'+day+'.sqlite3'
    document.body.appendChild(link);link.click();link.remove()
    window.setTimeout(()=>URL.revokeObjectURL(link.href),30000)
    tell('已请求下载备份，请在浏览器下载记录中核对文件。')
  }catch(e){fail(message(e))}finally{wait('')}
 }
 async function restore(){
  if(!file||!ok||busy)return
  if(pending().length){fail('本浏览器还有待保存的学习操作，重连确认后再恢复。');return}
  if(file.size>80*1024*1024){fail('备份超过 80 MB。请使用完整的学堂备份。');return}
  wait('restore');fail('');tell('')
  try{
    const result=await api<{backup:string}>('parent/restore',file)
    tell('恢复完成。恢复前的记录保存在数据目录的 backups 文件夹内，文件名为 '+result.backup+'。请让其他设备刷新页面。')
    if(picker.current)picker.current.value=''
    pick(undefined);agree(false);reload()
  }catch(e){fail(message(e))}
  finally{wait('')}
 }
 return <section className="parent-panel backup">
  <div className="between"><h2><HardDriveDownload size={23}/>备份与恢复</h2>
   <button className="soft" disabled={!!busy} onClick={download}>{busy==='save'?'准备中…':'下载学习备份'}</button></div>
  <p>包含教材核对、课堂进度、任务、作答、错题、报告与抽查。家长口令和设备权限保留在原电脑上。请妥善保管备份。</p>
  {net?.folder&&<p className="muted">数据目录 <code>{net.folder}</code></p>}
  <details>
   <summary>从学堂备份恢复</summary>
   <p>请先让其他设备退出学习，确认没有待保存的答案。恢复会把所有学习记录换回备份当时的状态。系统会在替换前保留一份当前记录。</p>
   <label className="file-choice"><FileUp size={19}/>选择 .sqlite3 备份
     <input type="file" ref={picker} accept=".sqlite3" onChange={e=>{pick(e.target.files?.[0]);agree(false);fail('');tell('')}}/>
   </label>
   {file&&<><label className="check"><input type="checkbox" checked={ok} onChange={e=>agree(e.target.checked)}/>我确认用 {file.name} 恢复全家的学习记录</label>
     <button className="danger" onClick={restore} disabled={!ok||!!busy}>{busy==='restore'?'正在核验并恢复…':'确认恢复'}</button></>}
  </details>
  <Alert msg={err}/>
  {msg&&<p className="saved" role="status">{msg}</p>}
 </section>
}
function Password(){
 const [old,prev]=useState(''),[pin,next]=useState(''),[confirm,again]=useState('')
 const [msg,tell]=useState(''),[err,fail]=useState(''),[busy,wait]=useState(false)
 async function change(e:FormEvent){
  e.preventDefault()
  if(busy)return
  tell('');fail('')
  if(pin!==confirm){fail('两次新口令不一致。');return}
  wait(true)
  try{
   await api('unlock',{old,pin,action:'change'})
   prev('');next('');again('')
   tell('家长口令已经更换。其他家长页面需重新解锁。')
  }catch(e){fail(message(e))}finally{wait(false)}
 }
 return <section className="parent-panel security"><h2><KeyRound size={22}/>家长口令</h2>
   <p>每 30 分钟需重新解锁。把设备交给孩子前，请点“锁定并返回学堂”。</p>
   <details><summary>更换家长口令</summary>
    <form onSubmit={change}>
     <label>原口令<input required type="password" value={old} onChange={e=>prev(e.target.value)} autoComplete="current-password"/></label>
     <label>新口令 · 至少 6 个字符<input required type="password" minLength={6} maxLength={80} value={pin} onChange={e=>next(e.target.value)} autoComplete="new-password"/></label>
     <label>再输入一次新口令<input required type="password" value={confirm} onChange={e=>again(e.target.value)} autoComplete="new-password"/></label>
     <Alert msg={err}/>{msg&&<p role="status" className="saved">{msg}</p>}
     <button className="soft" disabled={busy}>保存新口令</button>
    </form>
   </details>
 </section>
}
function Shutdown(){
 const [confirm,show]=useState(false),[err,fail]=useState(''),[busy,wait]=useState(false)
 async function stop(){
  if(pending().length){fail('还有待保存的答案，请重连电脑后再退出。');return}
  wait(true)
  try{await api('parent/stop',{});window.dispatchEvent(new Event('qt:stopped'))}
  catch(e){fail(message(e));wait(false)}
 }
 return <section className="parent-panel halt">
   <div className="between"><h2><Power size={21}/>退出学堂服务</h2>
    {!confirm&&<button className="line" onClick={()=>show(true)}>停止服务</button>}</div>
   <p className="muted">只关浏览器不会停止学堂。停止后，所有设备都需等电脑再次启动学堂才能学习。</p>
   {confirm&&<div className="question-confirm">
    <p>请先确认所有设备的答案都已保存。</p>
    <div className="buttons"><button className="line" onClick={()=>show(false)}>继续运行</button>
    <button className="danger" onClick={stop} disabled={busy}>确认停止</button></div>
   </div>}
   <Alert msg={err}/>
 </section>
}
export function Settings({gate,day,reload}:{gate:Gate;day:string;reload:()=>void}){
 const [net,setNet]=useState<Network>()
 const [err,fail]=useState(''),[remove,ask]=useState(false)
 async function forget(){
   try{await api('forget',{});go('today');reload()}catch(e){fail(message(e))}
 }
 return <div className="settings">
   <h1>家庭设置</h1>
   {gate.local?<><Connection onNetwork={setNet}/><Devices online={!!net?.address}/>
    <Backups net={net} day={day} reload={reload}/><Password/>{net?.canStop&&<Shutdown/>}</>:
    <section className="parent-panel"><h2><Smartphone size={21}/>已确认的家庭设备</h2>
     <p>这里可以看报告、安排任务和调整进度。网络连接、设备授权、更换口令及备份恢复请在电脑主机上操作。</p>
     <p>家长权限每 30 分钟需重新解锁。把设备交给孩子前，请先锁定家长中心。</p>
     <a className="back" href="#parent/progress">核对教材与课堂进度 <ChevronRight size={18}/></a>
     <details><summary>不再使用这台设备</summary><p>下次使用需要家长在主机上重新确认。</p>
      {!remove?<button className="line" onClick={()=>ask(true)}>解除配对</button>:<button className="danger" onClick={forget}>确认解除配对</button>}
      <Alert msg={err}/>
     </details>
    </section>}
 </div>
}

