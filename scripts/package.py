"""Create a checksum-verified archive of prebuilt offline assets and a windowless Windows host."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NAME="青团学堂"
def freeze(stage):
    assert sys.platform=='win32' and platform.machine().upper()=='AMD64'
    args=[sys.executable,'-m','PyInstaller','--windowed','--onedir','--noupx','--name',NAME,
        '--icon',str(ROOT/'tools/qingtuan.ico'),'--version-file',str(ROOT/'tools/windows-version.txt'),
        '--distpath',str(stage/'dist'),'--specpath',str(stage),'--workpath',str(stage/'work'),
        '--hidden-import','win32timezone','--hidden-import','uvicorn.loops.asyncio',
        '--hidden-import','uvicorn.protocols.http.h11_impl','--hidden-import','uvicorn.lifespan.off','--hidden-import','uvicorn.lifespan.on',
        '--hidden-import','win32crypt',
        '--hidden-import','win32com.client','--hidden-import','pythoncom',
        '--log-level','WARN',str(ROOT/'launcher.py')]
    subprocess.run(args,cwd=ROOT,check=True)
    folder=stage/'dist'/NAME
    require(folder/'青团学堂.exe')
    return folder

def require(path):
    if not path.exists():raise FileNotFoundError(path)

def assets(folder):
    dest=folder/'_internal'
    # Only these three trees are served. No source models, records or unfinished assets.
    for item in ('media','content','client/dist'):
        source=ROOT/item
        require(source)
        target=dest/item
        shutil.copytree(source,target)
    assert len(list((dest/'media').glob('*.mp3')))==len(json.loads((dest/'content/narration.json').read_text('utf8')))
    for name in ('家庭使用指南.html','NOTICE.md','docs/使用指南.md','docs/课程覆盖.md','docs/逐课覆盖.csv','docs/plan','docs/练习单','docs/验收结果.md','docs/专项训练验收.md','docs/智能辅导指南.md','docs/智能辅导验收.md','docs/手写语音与工具.md','docs/语音安全入口.md','docs/手写语音盲测.md','docs/苏州二上资料与题型.md','docs/迭代记录.md','docs/implementation-handoff.md','docs/design-qa.md','docs/evidence','curriculum/baseline','tools/先读我.txt','tools/licenses'):
        s=ROOT/name
        if not s.exists():continue
        t=folder/('先读我.txt' if s.name=='先读我.txt' else name)
        t.parent.mkdir(parents=True,exist_ok=True)
        if s.is_dir():shutil.copytree(s,t)
        else:shutil.copy2(s,t)
    for file in folder.rglob('*'):
        assert file.suffix not in ('.sqlite3','.db','.log','.pyd.bak','.env','.onnx','.dpapi','.new')
    return folder

def archive(folder,path):
    path.parent.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(folder.rglob('*')):
            if file.is_file():z.write(file,file.relative_to(folder.parent).as_posix())
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
    print(str(path),path.stat().st_size,'bytes',hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--deliver',action='store_true')
    a.add_argument('--folder',default='v1.5.1')
    options=a.parse_args()
    work=ROOT/'.work'
    work.mkdir(exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='pack-',dir=work))
    folder=assets(freeze(stage))
    if options.deliver:
        for name in ('家庭使用指南.html','NOTICE.md','docs/使用指南.md','docs/验收结果.md','docs/智能辅导指南.md','docs/智能辅导验收.md','docs/手写语音与工具.md','docs/语音安全入口.md','docs/手写语音盲测.md','docs/苏州二上资料与题型.md','docs/逐课覆盖.csv','docs/design-qa.md','docs/evidence','tools/licenses/README.md','先读我.txt'):
            require(folder/name)
        output=ROOT/'release'/options.folder/'青团学堂-Windows-x64.zip'
    else:
        output=stage/'test.zip'
    archive(folder,output)
    (work/'candidate.txt').write_text(str(output),encoding='utf8')
    print('READY',folder,flush=True)
if __name__=='__main__':main()

