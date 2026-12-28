"""Width and hit areas for the real child exercise components, not a substitute for interaction testing."""
from browser_flow import *
from collections import Counter
import subprocess

def screens(pack):
    for q in pack['items'].values():
        base={**q,'work':q['id'],'tries':0,'level':0,'revision':0}
        if q.get('answer'):
            for k in ('why','answer','hints','hintArt','resultArt','hintSound'):base.pop(k,None)
            if q.get('listen'):
                base['audio']=[dict(src=v['src'],lang=v['lang']) for v in q['audio']]
                base['skill']=q['skill'].split(' · ')[0]
        yield {'q':base,'stage':'question'}
        if q.get('answer'):
            hint={**base,'tries':2,'level':2,'hint':q['hints'][1]}
            if 'hintArt' in q:hint['art']=q['hintArt']
            if 'hintSound' in q:hint['hintSound']=q['hintSound']
            if q['kind']=='choice':hint['last']=next(o for o in q['options'] if o!=q['answer'])
            yield {'q':hint,'stage':'hint'}
            result={**hint,'why':q['why'],'answer':q['answer'],'level':3,'audio':q['audio']}
            if 'resultArt' in q:result['art']=q['resultArt']
            yield {'q':result,'stage':'explain'}
def run(kind,widths):
    (ROOT/'.work').mkdir(exist_ok=True)
    subprocess.run(['node','tests/measure.cjs'],cwd=ROOT,check=True)
    with tempfile.TemporaryDirectory(prefix='界面检查 ') as tmp, sync_playwright() as pw,serve(tmp) as (url,study):
        engine=getattr(pw,kind)
        b=engine.launch(executable_path=engine.executable_path)
        exceptions=[]
        def resources(rt):
            file=rt.request.url.removeprefix(url)
            if file in ('measure.js','measure.css'):rt.fulfill(path=ROOT/'.work'/file)
            elif file=='check.html':
                rt.fulfill(content_type='text/html; charset=utf-8',body='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel=stylesheet href="/measure.css"></head><body><div id="test"></div><script type="module" src="/measure.js"></script></body></html>')
            elif rt.request.url.startswith(url):rt.continue_()
            else:rt.abort()
        def fresh(width):
            ctx=b.new_context(viewport={'width':width,'height':800},is_mobile=kind!='firefox',has_touch=True,locale='zh-CN')
            p=ctx.new_page()
            p.on('pageerror',lambda error:exceptions.append(str(error)))
            p.route('**/*',resources)
            p.goto(url+'check.html')
            p.evaluate('c=>window.prepare(c)',study.catalog())
            return ctx,p
        items=list(screens(study.pack))
        badN=0
        for width in widths:
            start=time.time()
            ctx,p=fresh(width)
            data=[]
            # Yield between bursts of artificial synchronous remounts, including on WebKit.
            size=18 if kind=='webkit' else 45
            for i in range(0,len(items),size):
                try:
                    # Release native media resources during long synthetic mounting runs.
                    if kind=='webkit' and i and i%(size*40)==0:
                        ctx.close()
                        ctx,p=fresh(width)
                    data+=p.evaluate("qs=>window.measure(qs)",items[i:i+size])
                    if kind=='webkit':p.evaluate("() => new Promise(resolve => setTimeout(resolve, 0))")
                except Exception:
                    print(kind,width,'batch',i,items[i]['q']['id'],exceptions[:2],flush=True)
                    raise
            ctx.close()
            assert len(data)==len(items)
            bad=[o for o in data if o.get('missing') or o['bad'] or o['excess']]
            small=Counter(v for o in data for v in o['under'])
            stats={'browser':kind,'width':width,'examined':len(data),'under':small,'bad':bad,
                   'tallest':sorted(data,key=lambda d:-d['height'])[:6]}
            (ROOT/'.work'/f'measure-{kind}-{width}.json').write_text(json.dumps(stats,ensure_ascii=False,indent=1),encoding='utf8')
            print(kind,width,len(data),'records',len(bad),'overflow or overlap',small,round(time.time()-start,2),'s',bad[:1],flush=True)
            badN+=len(bad)
        b.close()
        assert not exceptions and not badN,(exceptions[:3],badN)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('widths',type=int,nargs='*',default=[360,768,1024,1366])
    parser.add_argument('--engine',default='chromium')
    args=parser.parse_args()
    run(args.engine,args.widths)

