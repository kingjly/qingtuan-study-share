"""Grade 2 literacy facts checked against the revised appendices, not the lesson examples."""
from pathlib import Path
from .core import clip, action, art
import json

TABLES = json.loads(Path(__file__).with_name('literacy.json').read_text(encoding='utf8'))
INDEX = {code: row for groups in TABLES.values() for row in groups for code in row['codes']}


def enrich(library):
    # The word list is for practice. A teacher's assignment is separate family data.
    # Kept for playback from a 1.0 handwriting snapshot after upgrade.
    prior=clip("选一个字，先观察，再描一描。对照课本范字，先找横中线和竖中线。可以在这里试写，也可以在纸上写两个。")
    library.media[prior['src'].split('/')[-1]]=dict(text=prior['text'],lang='zh')
    library.characters = {}
    for book, groups in TABLES.items():
        dest = library.characters[book] = []
        for row in groups:
            sounds = {}
            for word in row['words']:
                a = clip(word)
                library.media[a['src'].split('/')[-1]] = dict(text=word, lang='zh')
                sounds[word] = a['src']
            examples = {}
            for term in row['cues'].values():
                a=clip(term)
                library.media[a['src'].split('/')[-1]]=dict(text=term,lang='zh')
                examples[term]=a['src']
            dest.append({**row, "sounds":sounds, "examples":examples})


def handwriting(code):
    row = INDEX.get(code)
    if not row:
        return (action('认读选练','找一个喜欢的词，读给家人听。','从本页挑一个词，说出它的意思。这里不指定要写的字。',
                       '会认这个词，还能换一个句子读出来，就完成了。'),
                action('字词回顾','到课本附表里找一找。','选一个刚学过的字，找它在哪张表。','识字表练认读，写字表练书写，也可以两张表都有。'))
    task = action("写字表 · 练写","先看一看，选一个字试着写。",
        "这里是这课写字表里的字。看完笔顺，试着在纸上不看范字写一次。",
        "对照课本，检查部件位置和笔画。哪一笔容易忘？",art=art("writing",*row['write']))
    if not row['words']:
        return task,action("写字表 · 回想","把刚才的范字盖起来。","选一个练过的字，想一个带这个字的词，只写刚学的字。",
                      "翻开课本写字表逐笔对照。没有指定整词听写。")
    # Three to five examples here, all entries available in the dedicated word screen.
    sample = sorted(row['words'], key=lambda word:not any(ch in row['write'] for ch in word))[:5]
    return task,action("词语表 · 选练","挑词听写，写完再核对。",
        "这些词来自本课词语表，自己挑几个练。老师指定的范围看“老师听写单”。",
        "对照词语看看有没有少字、写错字。不会写的先标出来，请家人帮忙。",
        audio=[clip(word, row['words'][word]) for word in sample],dictation=True)

