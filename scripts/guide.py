"""Create a printable offline family handbook with a searchable six-book index."""
import base64,csv,re,html,json
from pathlib import Path
import markdown
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs'
esc=html.escape

def image(src):
    path=src.resolve()
    assert path.is_relative_to(ROOT)
    mime='image/svg+xml' if src.suffix=='.svg' else 'image/png'
    return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode('ascii')

def samples():
    """Small, transcript-labelled excerpts from the actual bundled MP3s."""
    tracks = [
        ('语文 · 去外婆家','zh','山雀在树枝上跳来跳去。'),
        ('数学 · 青团装盒','zh','十四个青团，每盒装四个。最多装满几盒，还剩几个？'),
        ('英语 · Unit 4 Autumn','en','I see a pumpkin.'),
    ]
    source = json.loads((ROOT/'content/narration.json').read_text('utf8'))
    files = {(v['lang'], v['text']): name for name,v in source.items()}
    items = []
    for sample,(title,lang,transcript) in zip(('chinese','math','english'),tracks,strict=True):
        name = files[(lang, transcript)]
        assert name == Path(name).name
        recording = (ROOT / 'media' / name).read_bytes()
        alternate = DOC / 'evidence' / (sample + '.mp3')
        alternate.write_bytes(recording)
        encoded = base64.b64encode(recording).decode('ascii')
        items.append(
            f'<div class="track"><div><b>{esc(title)}</b><div lang="{lang}">{esc(transcript)}</div></div>'
            f'<audio controls preload="metadata" aria-label="{esc(title)}试听">'
            f'<source src="data:audio/mpeg;base64,{encoded}" type="audio/mpeg">'
            f'<source src="docs/evidence/{sample}.mp3" type="audio/mpeg">'
            '请使用学堂里的听读按钮试听。</audio></div>'
        )
    return ('<aside id="samples" aria-label="三科试听"><h3>听听三科示范</h3>'
            '<p>这三段合成语音来自学堂里的练习。直接点播放，关掉网络也能听。</p>'
            + ''.join(items)
            + '<details><summary>指南里听不到声音？</summary>'
              '<p>可以用 Edge 或 Chrome 打开指南，或在学堂里点听读。也可以直接打开随包的 MP3 文件。</p>'
              '<p><a href="docs/evidence/chinese.mp3">语文示范</a>　'
              '<a href="docs/evidence/math.mp3">数学读题</a>　'
              '<a href="docs/evidence/english.mp3">英语示范</a></p>'
              '<p>文件放在学堂文件夹的 docs 里，打开 evidence 就能找到 chinese.mp3、math.mp3 和 english.mp3。</p>'
              '</details></aside>')

def main():
    text=(DOC/'使用指南.md').read_text('utf8')
    head,*sections=re.split(r'(?m)^## ',text)
    nav=[]
    pieces=[]
    names=['start','review','training','tutor','everyday','help','reading','reports','join','offline','backup','verify']
    assert len(names)==len(sections)
    for i,(content,key) in enumerate(zip(sections,names),1):
        title,body=content.split('\n',1)
        fragment=markdown.markdown(body,extensions=['tables','sane_lists'])
        def illustrate(m):
            alt,src=m.groups()
            return ('<figure><button type="button" class="zoom" aria-label="放大查看'+alt+'">'
                    '<img alt="'+alt+'" src="'+image(DOC/src)+'"></button>'
                    '<figcaption>'+alt+'<small> · 点图放大</small></figcaption></figure>')
        fragment=re.sub(r'<p><img alt="([^"]*)" src="([^"]+)".*?/></p>',illustrate,fragment)
        def rel(m):
            path=m[1]
            if path.startswith(('https://','http://')):return m[0]
            target=(DOC/path).resolve()
            assert target.is_file(),target
            return 'href="'+target.relative_to(ROOT).as_posix()+'"'
        fragment=re.sub('href="([^"]+)"',rel,fragment)
        if key=='reading':
            fragment=samples()+fragment
        nav.append(f'<a href="#{key}">{esc(title)}</a>')
        pieces.append(f'<section id="{key}"><h2><span>{i:02}</span>{esc(title)}</h2>{fragment}</section>')
    rows=[]
    counts={}
    with (DOC/'逐课覆盖.csv').open(encoding='utf-8-sig') as f:
        source=csv.DictReader(f)
        for row in source:
            b,t,u,skill=[esc(row[k]) for k in ('分册','教学条目','单元','学习目标')]
            counts[b]=counts.get(b,0)+1
            qty=' / '.join(row[k] for k in ('预习','复习','练习','拓展'))
            rows.append(f'<tr data-book="{b}"><td>{b}</td><td>{u}</td><td><b>{t}</b><br>{skill}</td><td>{qty}</td></tr>')
    assert len(rows)==212 and len(counts)==6
    options=''.join(f'<option value="{b}">{b} · {c} 项</option>' for b,c in counts.items())
    template=(ROOT/'scripts/guide_template.html').read_text(encoding='utf8')
    for k,v in dict(LOGO=image(ROOT/'client/public/leaf.svg'),HERO=image(ROOT/'client/public/river.svg'),
                    NAV=''.join(nav),SECTIONS=''.join(pieces),OPTIONS=options,ROWS=''.join(rows)).items():
        template=template.replace('%%'+k+'%%',v)
    assert '%%' not in template
    out=ROOT/'家庭使用指南.html'
    out.write_text(template,encoding='utf8')
    print(out.name,len(pieces),'sections',len(rows),'items',out.stat().st_size)
if __name__=='__main__':main()

