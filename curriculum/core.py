"""Authoring helpers. The baseline CSV files are deliberately not read here."""
from __future__ import annotations
import hashlib
from .readout import instruction
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
PACK = ROOT / "content" / "courses.json"
VERSION = "2026.12-r3"
SUBJECTS = dict(c="语文", m="数学", e="英语")
STAGES = dict(preview="课前预习",review="课后复习",practice="练习",extend="拓展")
UNITS = {
    "ca":"第一单元·阅读|第二单元·识字|第三单元·阅读|第四单元·阅读|第五单元·阅读|第六单元·阅读|第七单元·阅读|第八单元·阅读|课后专项",
    "cb":"第一单元·阅读|第二单元·阅读|第三单元·识字|第四单元·阅读|第五单元·阅读|第六单元·阅读|第七单元·阅读|第八单元·阅读|课后专项",
    "ma":"一 1-6的表内乘法|二 1-6的表内除法|奇妙的七巧板|三 7-9的表内乘除法|生活中的方向|四 认识三位数|五 两位数加、减两位数|欢乐购物街|六 有余数的除法|期末复习",
    "mb":"一 厘米和米|综合实践活动：我们的“身体尺”|二 简单的数量关系（二）|综合实践活动：时间有多长|三 两位数乘、除以一位数|四 数据分类（二）|五 认识四位数|综合与实践：1200有多大|六 两、三位数的加法和减法|七 图形的初步认识（三）|一、二年级复习",
    "ea":"Unit 1 She's my aunt|Unit 2 I have a rabbit|Unit 3 It has a short tail|Unit 4 Autumn|Project 1 An animal book|Unit 5 Have some juice, please!|Unit 6 We like our school|Unit 7 Let's clean up!|Unit 8 My dad is a doctor|Project 2 A fancy-dress party|Picture dictionary|Word lists",
    "eb":"Unit 1 Where's Kitty?|Unit 2 Dinner is ready!|Unit 3 We all like PE!|Unit 4 I have big eyes|Project 1 We are friends!|Unit 5 Can you?|Unit 6 Let's go shopping!|Unit 7 Summer|Unit 8 Don't push, please|Project 2 Summer camp|Picture dictionary|Word lists",
}
EDITION = dict(ca="统编人教 · 修订版",cb="统编人教 · 修订版",ma="苏教版 · 新教材",mb="苏教版 · 新教材",ea="译林 2A · 一年级起点",eb="译林 2B · 八单元")
BOOKS = {key:dict(id=key,subject=key[0],name=SUBJECTS[key[0]]+("二上" if key[1]=='a' else "二下"),
                  edition=EDITION[key],version={"c":"pep-revised-","m":"js-new-","e":"yl-eight-"}[key[0]]+key,
                  verify="秋季公开目录" if key[1]=='a' else "春季实书待核") for key in UNITS}
def digest(*values: Any, length: int=16) -> str:
    return hashlib.sha256(json.dumps(values,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:length]

def clip(s: str, translation: str="", *, read: str="", lang: str="") -> dict:
    lang=lang or ('zh' if any('\u4e00'<=c<='\u9fff' for c in s) else 'en')
    ident = digest(lang,read or s)
    return dict(text=s,translation=translation,lang=lang,src="/media/"+ident+".mp3",read=read or s)

def quiz(skill:str, prompt:str, answer:str, others:list[str], hint:str, demo:str, why:str, **opts) -> dict:
    options = [answer, *others]
    if len(set(options))!=len(options) or not all(options):
        raise ValueError((prompt,options))
    return dict(kind="choice",skill=skill,prompt=prompt,options=options,answer=answer,hints=[hint,demo],why=why,**opts)

def action(skill:str, prompt:str, body:str, check:str, **opts) -> dict:
    """An activity with self-assessment criteria, never machine scored."""
    return dict(kind="open",skill=skill,prompt=prompt,body=body,why=check,**opts)

def readalong(skill:str, prompt:str, lines:list[dict], check:str, **opts) -> dict:
    return dict(kind="speak",skill=skill,prompt=prompt,audio=lines,why=check,**opts)

def art(kind:str, *values:Any) -> dict:
    return dict(type=kind,values=values)

class Library:
    def __init__(self):
        self.lessons = {}
        self.items = {}
        self.media = {}
        self.extra = {}
    def add(self,code,title,topic,goal,*,preview=None,review=None,practice=None,extend=None,variants=None):
        book=code[:2]
        unit=UNITS[book].split('|')[int(code[2:4])-1]
        edition=BOOKS[book]['version']
        key=code+'-'+digest(edition,unit,title,length=10)
        assert key not in self.lessons
        lesson=dict(id=key,code=code,title=title,topic=topic,goal=goal,book=book,unit=unit,subject=code[0],edition=edition,stages={})
        def register(q):
            q=q.copy()
            if book[0]=='e' and q['kind']=='choice' and not q.get('listen') and all(o.isascii() for o in q['options']):
                voices={}
                for option in q['options']:
                    sound=clip(option,lang='en')
                    self.media[sound['src'].split('/')[-1]]=dict(lang='en',text=option)
                    voices[option]=sound['src']
                # The order of the map must not expose which option was authored first.
                q['voices']=dict(sorted(voices.items()))
            if book=='ea' and q.get('track') in ('dialog','talk'):
                # Provide optional playback of every response, or a model after speaking.
                texts=([q['model']] if q.get('model') else
                       sorted({o for field in q['fields'] for o in field['options']}))
                q['samples']={}
                for text in texts:
                    sound=clip(text,lang='en')
                    self.media[sound['src'].split('/')[-1]]=dict(lang='en',text=text)
                    q['samples'][text]=sound['src']
            for b in q.get('audio',[]):
                self.media[b['src'].split('/')[-1]]={"lang":b['lang'],"text":b['read']}
            q["audio"]=[{k:v for k,v in a.items() if k!='read'} for a in q.get("audio",[])]
            q.update(lesson=key,point=key+"-"+digest(q["skill"],length=10))
            # The identity covers the answer and support material, not its display order.
            item=digest(q,length=22)
            # Optional reading assistance does not change the identity of an exercise.
            script=instruction(q)
            if script:
                spoken=clip(script,lang='zh')
                self.media[spoken['src'].split('/')[-1]]=dict(lang='zh',text=script)
                q['readQuestion']=spoken['src']
            if 'options' in q:
                q["options"]=sorted(q["options"],key=lambda v:digest(item,v))
                if q["kind"]=="order" and ' → '.join(q['options'])==q["answer"]:
                    q["options"]=q["options"][1:]+q["options"][:1]
            q['id']=item
            self.items[item]=q
            return item
        # Extra exercises stay assignable from their original lesson.
        added=self.extra.pop(code,[])
        if added:
            practice=(practice or [])+[q if q.get('track') else {**q,'challenge':True} for q in added]
        for s,entries in zip(STAGES,(preview,review,practice,extend)):
            if entries:
                lesson['stages'][s]=[register(q) for q in entries]
        lesson["variants"]=[register(q) for q in variants or []]
        self.lessons[key]=lesson

    def write(self):
        assert not self.extra, list(self.extra)
        PACK.parent.mkdir(exist_ok=True)
        MEDIA.mkdir(exist_ok=True)
        from . import papers
        obj=dict(rounds=getattr(self,'rounds',{}),papers=papers.build(self.characters),version=VERSION,books=BOOKS,lessons=dict(sorted(self.lessons.items())),items=self.items,
                 characters=getattr(self,'characters',{}),
                 superseded=json.loads(Path(__file__).with_name('superseded.json').read_text(encoding='utf8')))
        PACK.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding="utf-8")
        (PACK.parent/"narration.json").write_text(json.dumps(self.media,ensure_ascii=False,sort_keys=True,indent=1),encoding="utf-8")
        print(f"{len(self.lessons)} 个学习条目，{len(self.items)} 个题目及活动，{len(self.media)} 段示范。")

