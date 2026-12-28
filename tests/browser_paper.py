"""Check the print layout and save an offline booklet with the answer pages at the end."""
from browser_flow import *
import fitz

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="纸笔练习 ") as tmp, sync_playwright() as pw,serve(tmp) as (url,s):
        engine=pw.chromium
        b=engine.launch(executable_path=engine.executable_path)
        page=b.new_page(viewport=dict(width=360,height=800))
        page.set_default_timeout(4800)
        for book in ('ca','cb'):
            parts=[]
            for i in range(1,9):
                unit=book+f'{i:02}'
                page.goto(url+'#review/'+book+'/'+unit)
                click(page,'单元纸笔练习')
                expect_text(page,s.pack['papers'][unit]['title'])
                assert_width(page)
                page.emulate_media(media='print')
                first=fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype='pdf')
                assert len(first)==1,(unit,len(first))
                assert '家长核对' not in first[0].get_text()
                page.emulate_media(media='screen')
                click(page,'家长核对要点')
                assert_width(page)
                page.emulate_media(media='print')
                pdf=fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype='pdf')
                if len(pdf)!=2:print(unit,[(p.get_text()[:30],p.get_text()[-44:]) for p in pdf])
                assert len(pdf)==2 and '核对要点' in pdf[1].get_text(),(unit,len(pdf))
                for pg in pdf:
                    assert min(w[0] for w in pg.get_text('words'))>24
                    assert max(w[2] for w in pg.get_text('words'))<pg.rect.width-24
                page.emulate_media(media='screen')
                parts.append(pdf)
                if unit=='ca08':
                    pdf.save(out/'语文二上第八单元练习与核对.pdf',garbage=4,deflate=True)
                    pdf[0].get_pixmap().save('.work/ca08-check.png')
            merged=fitz.open()
            for idx in [0,1]:
                for doc in parts:merged.insert_pdf(doc,from_page=idx,to_page=idx)
            merged.set_toc([[1,f'第{i+1}单元 · '+('家长核对' if k else '纸笔练习'),1+i+8*k] for k in [0,1] for i in range(8)])
            merged.save(out/(s.pack['books'][book]['name']+'单元练习与核对.pdf'),garbage=4,deflate=True)
            print(book,'8 张单页练习、8 张独立核对页通过')
        b.close()
if __name__=='__main__':run(ROOT/'docs'/'练习单')

