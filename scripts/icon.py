"""Render the application's own vector mark to a Windows multi-size resource."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from struct import pack
root=Path(__file__).resolve().parents[1]
sizes=[16,24,32,48,64,96,128,256]
header=pack('<HHH',0,1,len(sizes))
images=b''
svg=(root/'client/public/leaf.svg').read_text(encoding='utf8')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=pw.chromium.executable_path)
    p=b.new_page()
    p.set_content('<style>body{margin:0}svg{width:100%;display:block}</style>'+svg)
    for n in sizes:
        p.set_viewport_size({'width':n,'height':n})
        data=p.screenshot(omit_background=True)
        header+=pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(data),6+16*len(sizes)+len(images))
        images+=data
    b.close()
dest=root/'tools'/'qingtuan.ico'
dest.parent.mkdir(exist_ok=True)
dest.write_bytes(header+images)
print(dest,len(images))

