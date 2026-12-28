"""Collect the open stroke data only for characters used in this edition."""
from pathlib import Path
import json,shutil
ROOT=Path(__file__).resolve().parents[1]
def export():
    pack=json.loads((ROOT/'content/courses.json').read_text(encoding='utf-8'))
    dest=ROOT/'client/public/strokes'
    src=ROOT/'client/node_modules/hanzi-writer-data'
    dest.mkdir(exist_ok=True)
    chars=set()
    for q in pack['items'].values():
        for obj in (q.get('art',{}),q.get('hintArt',{})):
            if obj.get('type') in ('writing','startHanzi'):chars.update(obj['values'])
    missing=[]
    for ch in sorted(chars):
        p=src/(ch+'.json')
        assert len(ch)==1
        if p.is_file():shutil.copy2(p,dest/(str(ord(ch))+'.json'))
        else:missing.append(ch)
    shutil.copy2(src/'ARPHICPL.TXT',dest/'ARPHICPL.TXT')
    shutil.copy2(ROOT/'client/node_modules/hanzi-writer/LICENSE',dest/'HanziWriter-LICENSE.txt')
    (dest/"README.txt").write_text("Hanzi Writer Data · https://github.com/chanind/hanzi-writer-data\nSource: Make Me a Hanzi. Each file is the unmodified JSON for its decimal Unicode codepoint.\nCopyright (C) 1999 Arphic Technology Co., Ltd. See ARPHICPL.TXT in this directory.\n",encoding='utf-8')
    print(len(chars),'字。缺失',missing)
    assert not missing
if __name__=="__main__":export()

