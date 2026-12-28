import type {ReactNode} from 'react'
import {BookOpenText,ChefHat,NotebookPen,Music2,Palette,School,Milk,Stethoscope,GraduationCap,HeartPulse,Wheat,GlassWater,DoorOpen,Armchair,HardHat,Bike,Fish,Soup,Calculator,Volleyball,Languages,Eye,Ear,Smile,Megaphone,MessageCircleMore,IceCreamCone,WavesLadder,Sun,TreePalm,ShoppingBasket,Sofa,Shirt,Hand,Drumstick} from 'lucide-react'

function Pet({kind}:{kind:string}){
 const color:Record<string,string>={cat:'#ffc56a',dog:'#f4b072',giraffe:'#ffd778',hamster:'#eeb675',rabbit:'#fffaf1',bear:'#c8894f',monkey:'#b98053',tiger:'#ffae44'}
 const c=color[kind]
 const long=kind==='rabbit'||kind==='giraffe'
 const is= (...a:string[])=>a.includes(kind)
 return <g transform={long?'translate(9 20) scale(.82)':'translate(0 3)'}>
  {is('rabbit')?<g>{[33,67].map((x,i)=><g key={x} transform={'rotate('+(i?13:-13)+' '+x+' 25)'}><ellipse cx={x} cy="6" rx="11" ry="29" fill={c}/><ellipse cx={x} cy="5" rx="4" ry="17" fill="#ffa89b" stroke="none"/></g>)}</g>:
   is('cat')?<path d="M17 47 13 9Q14 2 39 22h22Q87 2 87 9l-4 38Z" fill={c}/>:
   is('giraffe')?<><path d="M38 26 35-5m26 30 5-29" strokeWidth="7"/><g fill="#bd7643"><circle cx="35" cy="-7" r="7"/><circle cx="66" cy="-7" r="7"/></g><path d="M26 32Q2 32 2 11q12-5 28 10m41 5q11-22 28-16-4 25-28 24" fill={c}/></>:
   is('dog')?null:
   [0,1].map(i=><g key={i}><circle cx={i?81:19} cy={is('monkey')?52:27} r={is('monkey')?16:14} fill={c}/>
     <circle cx={i?81:19} cy={is('monkey')?52:27} r="8" fill={is('hamster')?'#f29877':'#edb17c'} stroke="none"/></g>)}
   <path d="M12 56Q12 18 50 18T88 56Q88 88 50 88T12 56Z" fill={c}/>
   {is('cat')&&<path d="M17 35 16 11 34 24M83 35 84 11 66 24" stroke="none" fill={c}/>}
   {is('dog')&&<path d="M30 20Q4 13 4 52t27-32M70 20q26-7 26 32T70 20" fill="#b96b38"/>}
   {is('tiger')&&<path d="M39 22l2 10m20-10-2 10m-9-11v14M16 48l10 6m-10 8 10 2m58-16-10 6m10 8-10 2" strokeWidth="5"/>}
   {is('monkey')&&<path d="M50 40Q23 23 21 50t29 33q31-6 29-33T50 40" stroke="none" fill="#ffd6a3"/>}
   {is('giraffe')&&<path d="M47 26q8 2 6 10m27 18 3 8m-64-4 3-6" stroke="#b77437" strokeWidth="9"/>}
   {is('hamster')&&<ellipse cx="50" cy="63" rx="35" ry="23" fill="#fff6e0" stroke="none"/>}
   <ellipse cx="50" cy="67" rx={is('giraffe')?29:21} ry={15} fill={is('giraffe')?'#ffbc85':'#fff2d7'} stroke="none"/>
   <path d="M33 47v5m34-5v5" strokeWidth="6" stroke="#42372a"/>
   {is('giraffe')?<path d="M38 63h1m22 0h1m-19 9q6 5 13 0"/>:<><path d="M45 60q4-3 10 0l-5 4Z" fill="#523623"/>
   <path d="M39 69q5 6 11-3 5 9 11 3"/></>}
   {is('rabbit','cat','hamster')&&<path d="m3 59 21 3m-16 9 17-4m72-8-21 3m16 9-17-4" strokeWidth="2.6"/>}
 </g>
}

function Person({name}:{name:string}){
 const small=name==='child'
 const hair=name==='aunt'
 return <g>
  {hair&&<path d="M13 67Q7 8 49 8t38 59Z" fill="#935836"/>}
  <path d="M15 92q6-27 35-27t35 27Z" fill={hair?'#f09180':small?'#f7c34f':name==='uncle'?'#97cfa9':'#80bceb'}/>
  <path d="M45 76h10l2 13H43Z" fill={name==='dad'?'#db6b4c':'#fff6dc'}/>
  <path d="M20 40C20 3 80 3 80 40Q90 49 76 55 70 74 50 74T24 55Q10 50 20 40Z" fill="#ffdbab"/>
  <path d={hair?'M20 44Q8 5 48 5T81 44Q57 30 56 20 52 38 20 44Z':'M20 39Q12 23 23 18L17 8l18 4Q80-4 80 39L53 23Q36 36 20 39Z'} fill="#965c3b"/>
  <path d="M36 42v4m28-4v4M44 57q6 6 12 0" strokeWidth="4.6"/>
  {name==='uncle'&&<g strokeWidth="2.5"><circle cx="36" cy="44" r="10"/><circle cx="64" cy="44" r="10"/><path d="M46 44h8"/></g>}
  {small&&<path d="M17 26Q20-2 52 4t30 19l10 8H67l-8-6Z" fill="#f3984b"/>}
 </g>
}

export const extras:Record<string,ReactNode>={
 ...Object.fromEntries(['aunt','uncle','dad','child'].map(name=>[name,<Person name={name}/>])),
 ...Object.fromEntries(['cat','dog','rabbit','hamster','giraffe','bear','tiger','monkey'].map(kind=>[kind,<Pet kind={kind}/>])),
 juice:<><path d="M20 23h59l-7 65H28Z" fill="#d2edf7"/><path d="M24 42h52l-6 43H30Z" fill="#f7b434" stroke="none"/><path d="M46 61 59 10h26" strokeWidth="6" stroke="#e36a4f"/><circle cx="24" cy="28" r="15" fill="#ffbf48"/><path d="M15 18l18 20m-8-23-2 26" stroke="#fff0b6"/></>,
 tart:<><path d="M12 43l9 27q26 21 58 0l9-27" fill="#cd8041"/><ellipse cx="50" cy="42" rx="41" ry="26" fill="#ffca78"/><ellipse cx="50" cy="42" rx="32" ry="18" fill="#ffdc54"/><path d="m32 39 5-3m25 11 2-2m-19 4 4-2" stroke="#d58d30" strokeWidth="6"/></>,
 cupcake:<><path d="M16 49h68l-9 39H25Z" fill="#63bada"/><path d="m33 57 3 23m12-20 1 22m16-23-3 22" stroke="#d7f2ec"/><path d="M14 51Q5 39 23 33q-2-16 20-17 20 0 24 14 20-1 20 18-3 10-18 5-13 11-26 1Q30 61 14 51Z" fill="#ffdaac"/><circle cx="49" cy="16" r="10" fill="#ed6252"/></>,
 sandwich:<><path d="M8 68 49 28l43 40v10H8Z" fill="#f4a758"/><path d="M8 66q9-14 20-5 14-12 25-2 12-8 24-2 8-5 14 10Z" fill="#96c84e"/><path d="M8 53 45 10q5-4 10 0l36 43Z" fill="#ffde92"/><path d="m44 31 2-3m10 13h4" stroke="#be7d3b"/></>,
 desk:<><path d="M16 39h12v48H16zm55 0h12v48H71Z" fill="#bd8860"/><path d="M28 41h43v20H28Z" fill="#efbf7b"/><path d="M47 50h5"/><path d="M6 31h88v11H6Z" fill="#f8cb8a"/><path d="M19 21h34v9H19Z" fill="#8bbcd4"/><path d="M22 11h34v9H22Z" fill="#df7e74"/></>,
 table:<><path d="M25 43v40m51-40v40M49 42v27" strokeWidth="9"/><ellipse cx="50" cy="40" rx="43" ry="20" fill="#b67c45"/><ellipse cx="50" cy="34" rx="43" ry="20" fill="#f4c485"/></>,
 chair:<><rect x="25" y="10" width="51" height="33" rx="6" fill="#f4ae53"/><path d="M31 44v13m37-13v13M21 64v23m57-23v23" strokeWidth="6"/><rect x="14" y="54" width="72" height="12" rx="4" fill="#ef9b48"/></>,
 window:<><path d="M10 13h80v69H10z" fill="#a7e0f8"/><path d="M50 13v69M10 47h80M6 86h88" strokeWidth="6"/><path d="m22 35 10-9m28 42 11-10" stroke="#ecfbff" strokeWidth="6"/></>,
}
const symbols:Record<string,[typeof BookOpenText,string,string]>={
 read:[BookOpenText,'#3b775a','#baebc3'],write:[NotebookPen,'#4d6398','#c0d7ff'],sing:[Music2,'#83497f','#ffd4db'],
 draw:[Palette,'#81513b','#ffce7d'],school:[School,'#7d5034','#ffd47e'],yogurt:[Milk,'#396188','#d5eefb'],
 cook:[ChefHat,'#a25032','#ffe9bb'],doctor:[Stethoscope,'#286f87','#cbecff'],teacher:[GraduationCap,'#734789','#e0caf4'],
 nurse:[HeartPulse,'#ad3856','#ffddda'],farmer:[Wheat,'#987023','#ffe299'],door:[DoorOpen,'#70482f','#eeba80'],
 worker:[HardHat,'#82511e','#ffcd55'],bike:[Bike,'#3d6080','#c7e6fb'],fish:[Fish,'#2a6b88','#94d3e6'],
 soup:[Soup,'#874d2c','#ffd077'],meat:[Drumstick,'#87452e','#f9b59a'],maths:[Calculator,'#275978','#b8dcff'],
 pe:[Volleyball,'#285a8b','#fbe5a4'],english:[Languages,'#4b4b9e','#ddd8fe'],
 eye:[Eye,'#3c6284','#aed9ef'],ear:[Ear,'#995c39','#ffceb9'],face:[Smile,'#72395a','#ffd0a6'],
 shout:[Megaphone,'#973837','#fba495'],talk:[MessageCircleMore,'#3a6473','#b3ddd4'],
 icecream:[IceCreamCone,'#a34b48','#ffbdca'],pool:[WavesLadder,'#2e6283','#c3e9ff'],
 summer:[Sun,'#945412','#ffda5b'],beach:[TreePalm,'#396e3a','#b4eba2'],
 basket:[ShoppingBasket,'#854827','#f4c782'],sofa:[Sofa,'#3c5b75','#98c4f3'],shirt:[Shirt,'#285777','#9ddbdc'],
 water:[GlassWater,'#277797','#a7e6ff'],armchair:[Armchair,'#815287','#e6c7ff']
}
for(const [name,[SymbolIcon,stroke,fill]] of Object.entries(symbols)){
 extras[name]=<><circle cx="50" cy="50" r="46" fill={fill} stroke="none" opacity=".45"/>
  <SymbolIcon x="13" y="13" size={74} fill={fill} color={stroke} strokeWidth={1.4}/></>
}

const ball=<circle cx="50" cy="50" r="16" fill="#f58162" stroke="#a64131"/>
const box=<g><path d="M19 38h62v49H19Z" fill="#97caf2"/><path fill="#c9e7fd" d="M14 34h72v12H14Z"/><path fill="#fef6d3" d="M43 47h14v16H43Z"/></g>
const bowl=<><path d="M11 52q3 33 39 33t39-33Z" fill="#8fc9e9"/><path d="M33 82v7h34v-7M12 59h76" fill="#d8e6ee"/></>
const sleeve=<path fill="#f7ceb8" d="m34 10-23 9-8 47 15 5 12-35-3 53h46l-3-53 12 35 15-5-8-47-23-9Z"/>
Object.assign(extras,{
 on:<g transform="translate(0 2)">{box}<g transform="translate(0 -32)">{ball}</g></g>,
 under:<><g transform="translate(0 -25)">{box}</g><g transform="translate(0 30)">{ball}</g></>,
 behind:<><g transform="translate(18 -15)">{ball}</g>{box}</>,
 vase:<><path d="M36 9h28Q50 28 71 47c17 17 2 42-8 43H37C27 89 12 64 29 47q21-19 7-38Z" fill="#9acfee"/><path d="M22 61q13-13 28 0t28 0m-47 16h39M36 30h28" stroke="#426d9c" strokeWidth="5"/></>,
 rice:<><path d="M13 51q-4-15 9-17 6-14 19-9 12-12 21 1 17-3 20 13 7 2 5 12Z" fill="#fffef1"/><path d="m22 45 3-4m12-5 3 4m8 7 6-4m-2-11 5-2m10 12 1-3" stroke="#d6cbb2"/>{bowl}</>,
 noodles:<><path d="M54 18 94 8M53 24l41-5" strokeWidth="4.5"/><path d="M55 18q-9 6-3 18t-6 18m17-37q-7 5-1 16t-1 24m11-42q-6 8-2 17t-2 22" stroke="#df9833" strokeWidth="6"/>
   <path fill="#ffcb6a" d="M11 52q11-17 26-9 18-8 28 2 16-9 24 7Z"/>{bowl}</>,
 broccoli:<><path fill="#a4d769" d="M46 90V60L19 43l17-9 13 15 23-23 14 11-25 25v28Z"/><path fill="#60bd69" d="M49 50q-11 15-27 4-21-1-14-21 3-11 16-10 6-17 21-13 21-10 28 11 21-1 20 16-2 17-16 17-10 11-28-4Z"/><path d="m28 34-5 3m21-17-4 5m23 4 7 2" stroke="#c7f4a2"/></>,
 chinese:<><rect x="16" y="11" width="67" height="80" rx="8" fill="#ffcf88"/><path d="M35 11v79M30 73h52" stroke="#b25e32"/><text x="58" y="59" textAnchor="middle" fill="#8f4427" stroke="none" fontWeight="700" fontSize="36">文</text></>,
 nose:<><path fill="#ffd0b4" d="M39 15q-3 22-16 37-15 24 12 23 15 14 30 0 27 1 12-23-13-15-16-37"/><path d="M30 67q4-4 10 0m20 0q6-4 10 0" strokeWidth="5"/></>,
 mouth:<><path d="M8 43Q35 18 50 31 68 18 92 43 84 80 50 80 16 80 8 43Z" fill="#ec7970"/><path d="M10 43q39 12 80 0-38 36-80 0Z" fill="#fff7df"/></>,
 hair:<><path d="M16 87c-5-15-8-43 1-60C28 3 66 3 81 23q14 18 4 64H67L52 53 33 87Z" fill="#895136"/><ellipse cx="50" cy="52" rx="25" ry="27" fill="#ffe8ce"/><path fill="#9d6749" d="M21 52Q9 13 47 11c25-2 41 16 31 38q-13-3-25-20-6 15-32 23Z"/><path d="M28 30q3-6 11-8" stroke="#eec295" strokeWidth="4"/></>,
 skip:<><circle cx="50" cy="22" r="11" fill="#ffcb9c"/><path d="m50 34v23m-22-8 22-10 22 10M33 70l17-13 17 13" strokeWidth="7" stroke="#3f7797"/><path d="M27 49C-20 107 120 107 73 49" stroke="#e4802b" strokeWidth="5"/></>,
 skate:<><path d="M21 12h31l2 29 10 9q19 0 21 15l-2 5H16l-2-8 8-21Z" fill="#8fd0ef"/><path d="M33 70v13m31-13v13M10 84h62q14 0 17-12" stroke="#546a7b" strokeWidth="6"/><path d="M40 29h13M39 40h16M44 51h19M20 21h32"/></>,
 swim:<><path d="M11 72q10-11 20 0t20 0 20 0 20 0M11 86q10-11 20 0t20 0 20 0 20 0" stroke="#2585be" strokeWidth="5"/><circle cx="74" cy="47" r="11" fill="#ffcf94"/><path d="M20 62l31-24 15 24M51 39 33 23 14 37" fill="#86bce5" strokeWidth="6"/></>,
 dress:<><path d="m29 10 12-3q9 22 18 0l12 3-4 27 23 46q-38 20-80 0l23-46Z" fill="#eb8888"/><path d="M33 38h34m-37 8h40" stroke="#fff5c3" strokeWidth="6"/><path d="m44 56-5 17m17-17 5 17" stroke="#b14c52"/></>,
 skirt:<><path d="M28 23h44l20 55q-37 16-84 0Z" fill="#d99dd9"/><path d="M27 19h46v14H27Z" fill="#ffd67d"/><path d="M41 34 33 71m19-37v39m10-40 9 38" stroke="#ab63a6"/></>,
 shorts:<><path d="M16 18h68l7 60-33 3-8-27-8 27-33-3Z" fill="#75c0f2"/><path d="M16 31h68M12 69l31 3m14 0 31-3M30 31Q29 44 13 47m57-16q1 13 15 16M50 31v23"/></>,
 hat:<><ellipse cx="50" cy="66" rx="45" ry="17" fill="#ffbd52"/><path d="M19 62 26 27Q48 14 74 27l7 35Q50 75 19 62Z" fill="#ffcf70"/><path d="M21 52q27 11 58 0l2 10q-28 13-62 0Z" fill="#f4806f"/></>,
 blouse:<>{sleeve}<path d="m34 10 16 13 16-13 4 14-10 11-10-12-10 12-10-11Z" fill="#fff7dd"/><path d="M50 24v65M54 47h1m-1 11h1m-1 12h1"/></>,
 watermelon:<><path d="M8 29h84q0 51-42 51T8 29Z" fill="#66b66c"/><path d="M15 29h70q-3 41-35 41T15 29Z" fill="#f66b66" stroke="#e7faa8" strokeWidth="5"/><path d="M29 40v3m15 9v3m8-16v3m9 6v3m9-12v3" strokeWidth="4.5"/></>,
 push:<><Hand x="7" y="28" size="63" fill="#ffcfab" color="#945233" strokeWidth={1.5}/><path d="M85 10v80M53 19h21m-9-7 9 7-9 8" stroke="#d76248" strokeWidth="6"/></>,
 queue:<>{[20,50,80].map(x=><g key={x}><circle cx={x} cy="35" r="10" fill="#ffcb96"/><rect x={x-10} y="49" width="20" height="28" rx="8" fill="#77be94"/><path d={'M'+(x-5)+' 77v12m10-12v12'}/></g>)}<path d="M13 11h72m-8-6 8 6-8 6" stroke="#218767" strokeWidth="5"/></>
})

