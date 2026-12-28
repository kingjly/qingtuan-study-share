export const subjects={c:'语文',m:'数学',e:'英语'} as const
export type Subject=keyof typeof subjects
export const stages={preview:'课前预习',review:'课后复习',practice:'练习',extend:'拓展'} as const
export type Stage=keyof typeof stages
export const subkeys=Object.keys(subjects) as Subject[]
export const stagekeys=Object.keys(stages) as Stage[]
export const outcomes={independent:'独立答对',corrected:'自己改对',helped:'提示后答对',explained:'看过讲解',open:'已自查',speak:'已跟读'}
export type Outcome=keyof typeof outcomes
export interface Gate {epoch?:string;version?:string;preferred?:number;port?:number;local:boolean;state:'ok'|'setup'|'pending'|'revoked'|'expired';parent:boolean;setup:boolean;pin?:string}
export interface Book {id:string;name:string;subject:Subject;verify:string;edition:string;version:string}
export interface Lesson {reviewCount:number;deepCount:number;id:string;code:string;title:string;topic:string;goal:string;book:string;subject:Subject;unit:string;stages:Record<Stage,number>}
export type Round={items:string[];title:string;desc:string;fixed:boolean}
export type Topic={id:string;subject:Subject;name:string;desc:string;lanes:string[]}
export type Drill={topic:string;lane:string;mode:string;book:string;unit:string;tables:number[];amount:number;search:string;ahead:boolean}
export interface Catalog {training:Topic[];rounds:Record<string,Record<string,Round>>;sourceLessons:Record<string,string>;version:string;books:Record<string,Book>;lessons:Lesson[]}
export interface Plan {quiz?:string;tutorDoc?:string;tutorOrigin?:string;training?:string;ahead?:boolean;paused?:number;requested?:number;series?:string;mode?:string;limit?:number;book?:string;scope?:string;id:string;day:string;lesson:string;caption:string;stage:Stage;cycle:number;items:string[];done:number;total:number;source:string;note:string;missing?:boolean}
export type Totals={done:number;days:number;subjects:number;spoken:number;hands:number;recovered:number}
export type AssistState={handwriting:boolean;transcribe:boolean;dialogue:boolean;speak:boolean;remaining:number;mode:'free'|'practice'|'paper'|'quiz';work:string}
export interface Home {epoch:string;assist?:AssistState;tutor?:boolean;tutorCount?:number;roundResults:Record<string,Outcome>;coverage:Record<string,number>;deepReviewed:Record<string,number>;conflicts:string[];day:string;tasks:Plan[];resume:Plan|null;stats:Totals;pending:number;progress:Record<string,number>;reviewed:Record<string,number>;positions:Partial<Record<Subject,string>>;upcoming:Partial<Record<Subject,string>>;version:string}
export type Clip={src:string;text?:string;translation?:string;lang:'zh'|'en'}
export type Art={type:string;values:(number|string|number[]|string[])[]}
export type Field={label:string;options:string[]}
export interface Question {
 paper?:boolean;quizDraft?:string;
 hasCoach?:boolean;tutorSource?:boolean;selfRate?:boolean;wordPicture?:string;solutionClip?:Clip;
 fields?:Field[];revise?:number[];samples?:Record<string,string>;track?:string;model?:string
 challenge?:boolean;id:string;lesson:string;skill:string;kind:'choice'|'speak'|'open'|'number'|'order'|'parts';prompt:string;body?:string
 options?:string[];pictures?:Record<string,string>;voices?:Record<string,string>;art?:Art;why?:string;audio:Clip[];deck?:boolean;poem?:boolean;dictation?:boolean;hintSound?:string;readQuestion?:string;listen?:boolean;answer?:string
 work:string;last:string|null;result:Outcome|null;tries:number;level:number;revision:number;hint?:string;unit?:string
}
export type Activity={epoch:string;version:string;plan:Plan;questions:Question[]}
export type Answer={epoch?:string;id:string;work:string;how:'try'|'help'|'finish';revision:number;answer?:string;solo?:boolean}
export type Reply={status:'saved'|'replayed'|'changed';question:Question}
export type Mistake={id:string;revision:number;level:number;hasCoach?:boolean;lesson:string;caption:string;skill:string;prompt:string;body?:string;audio:Clip[];art?:Art;subject:Subject;solved:string|null;tries:number;day:string;why:string;available:boolean;original:boolean;stage:Stage;result:Outcome|null}
export type Start={quiz?:boolean;training?:Drill;series?:string;mode?:string;limit?:number;mix?:string;scope?:string;lesson?:string;stage?:Stage;task?:string;mistake?:string;original?:string;resume?:boolean}
export type Learn=(data:Start)=>void
export function title(l:Lesson){return l.title.replace(/^\d+\s+/,'').replace(/^(Unit|Project) \d+ /,'')}
export function go(page:string){window.location.hash=page}
export function dateText(s:string){
 const d=new Date(s+'T12:00:00+08:00')
 return Number(s.slice(5,7))+'月'+Number(s.slice(8,10))+'日  星期'+'日一二三四五六'[d.getUTCDay()]
}
export function offset(s:string,n:number){return new Date(Date.parse(s+'T00:00:00Z')+86400000*n).toISOString().slice(0,10)}
export function group<T>(arr:T[],by:(a:T)=>string){
 const result:Record<string,T[]>={}
 for(const t of arr)(result[by(t)]??=[]).push(t)
 return result
}
export const message=(e:unknown)=> e instanceof Error?e.message:'暂时没有连上主机，请再试一次。'

