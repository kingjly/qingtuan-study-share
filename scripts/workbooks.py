"""Build the offline booklets from the same fixed sets and SVGs used on screen."""
import json,subprocess
from pathlib import Path
import fitz
from extension import extra_pages
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]

def build():
    pack=json.loads((ROOT/'content/courses.json').read_text('utf-8'))
    extras=extra_pages(pack)
    subprocess.run(['node','scripts/workbooks.cjs'],cwd=ROOT,check=True)
    public=ROOT/'client/public/booklets'
    docs=ROOT/'docs/练习单'
    for d in [public,docs]:d.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as w:
        browser=w.chromium.launch(executable_path=w.chromium.executable_path)
        page=browser.new_page()
        page.set_content('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>青团学堂 · 二年级上册</title><body><div id="root"></div></body></html>')
        page.add_style_tag(path=ROOT/'scripts/rounds.css')
        page.add_script_tag(path=ROOT/'.work/print.js')
        page.emulate_media(media='print')
        for book,subject in [('ca','语文'),('ma','数学'),('ea','英语')]:
            forms=[[pack['items'][k] for k in pack['rounds'][book][f]['items']] for f in ('form1','form2')]
            page.evaluate('d=>window.paint(d)',dict(subject=subject,forms=forms,extras=extras[book]))
            page.evaluate('document.fonts.ready')
            issues=page.evaluate("""()=>[...document.querySelectorAll('section,main,.sheet')].filter(
                 e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).map(e=>[e.innerText.slice(0,40),e.scrollHeight-e.clientHeight,e.scrollWidth-e.clientWidth])""")
            if issues:raise ValueError((subject,issues))
            pdf=page.pdf(prefer_css_page_size=True,print_background=True)
            with fitz.open(stream=pdf,filetype='pdf') as doc:
                assert len(doc)==12
                for i in (0,1,3,7,8,9,11):
                    assert doc[i].get_text().strip()
                    doc[i].get_pixmap().save(ROOT/'.work'/f'{book}12-{i}.png')
            (public/(book+'.pdf')).write_bytes(pdf)
            (docs/(subject+'二上期末闯关.pdf')).write_bytes(pdf)
            print(subject,len(pdf))

if __name__=='__main__':build()
