"""Offline replay of the previous paired controlled recognition experiment.
The fixture contains only provider answers about non-personal practice samples.
"""
import json
from pathlib import Path
from school.tutor_content import collect,mark_photos,from_model,norm
from school.router import M4,FLASH
TRUTH={'hand1':'48 7 53 33 5 7 32 _ 44 8 63 42'.split(),
       'hand2':'42 6 63 43 6 _ 36 65 54 8 56 32'.split(),
       'dictate':'海羊 花园 公圆 在见 白云 _'.split()}
MATH='48 6 63 33 5 7 36 65 44 8 63 32'.split()
ANS={'hand1':MATH,'hand2':MATH,'dictate':'海洋 花园 公园 再见 白云 学校'.split()}
SIZE={'hand1':12,'hand2':12,'dictate':6,'math':11,'cn':8,'en':7}
def replay(model):
    first={}
    final={}
    for r in json.loads(Path(__file__).with_name('fixtures').joinpath('tutor_recognition.json').read_text('utf8')):
        if r['model']!=model:continue
        key=r['page']
        data,whole=collect(r['reply'])
        complete=whole and len(data)==len({x['id'] for x in data})==SIZE[key]
        first.setdefault(key,complete)
        final[key]=(data,complete)
    equal=miss=fp=tp=hold=0
    for k,truth in TRUTH.items():
        data=final[k][0]
        items=[from_model(v,i) for i,v in enumerate(data,1)]
        mark_photos(items,[dict(num=str(i+1),answer=x) for i,x in enumerate(ANS[k])])
        for idx,(row,r,gold,written) in enumerate(zip(items,data,ANS[k],truth,strict=True)):
            assert row['num']==str(idx+1)
            truly_wrong=written not in ('_',gold)
            equal+=(row['read'] or '_')==written
            tp+=truly_wrong and r['state']=='错'
            fp+=not truly_wrong and r['state']=='错'
            miss+=truly_wrong and r['state']!='错'
            hold+=bool(row['flag'] or row['decision'] in ('空','待核'))
            if k=='dictate' and idx in (0,2):
                assert row['flag'] and row['decision']!='对'
            if k=='hand2' and idx==3:
                assert row['read'] in ('33','53') and row['read']!='43'
    return dict(first=sum(first.values()),final=sum(v[1] for v in final.values()),
        extracted=sum(len(v[0]) for v in final.values()),equal=equal,tp=tp,miss=miss,fp=fp,flagged_or_blank=hold)
def test_replay():
    a,b=replay(M4),replay(FLASH)
    print(M4,a,FLASH,b)
    assert [a[k] for k in ('first','final','extracted','equal','tp','miss','fp')]==[4,6,56,27,9,3,0]
    assert [b[k] for k in ('first','final','extracted','equal','tp','miss','fp')]==[5,5,54,28,11,1,0]

