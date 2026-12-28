"""Copy notices from the actual wheel and npm versions used for a Windows build."""
from pathlib import Path
import sys,shutil,json,importlib.metadata as meta
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'tools/licenses'

def keep(source,name):
    assert source.is_file() and source.stat().st_size>100,source
    shutil.copyfile(source,OUT/name)
    return name

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    index=['# 安装包使用的依赖与许可文件','','| 名称 | 版本 | 原文 |','| --- | --- | --- |']
    def record(name,version,files):
        assert files,name
        links=' · '.join('[许可'+(str(i+1) if len(files)>1 else '')+']('+f+')' for i,f in enumerate(files))
        index.append(f'| {name} | {version} | {links} |')
    record('Python',sys.version.split()[0],[keep(Path(sys.base_prefix)/'LICENSE.txt','Python.txt')])
    for package in ['annotated-doc','annotated-types','anyio','cffi','click','colorama','cryptography','fastapi','h11','idna',
        'packaging','Pillow','pycparser','pydantic','pydantic-core','pyinstaller','pywin32','qrcode','starlette','typing-extensions','typing-inspection','uvicorn']:
        d=meta.distribution(package)
        licenses=[]
        for f in (d.files or []):
            if not f.name.lower().startswith(('license','copying')):continue
            if package=='pywin32' and not str(f).lower().startswith(('win32/','win32com/','pythonwin/')):continue
            licenses.append(keep(d.locate_file(f),package+'-'+str(len(licenses)+1)+'.txt'))
        record(package,d.version,licenses)
    for name in ['react','react-dom','scheduler','lucide-react','hanzi-writer','hanzi-writer-data','vite']:
        folder=ROOT/'client/node_modules'/name
        version=json.loads((folder/'package.json').read_text('utf8'))['version']
        files=[keep(folder/('ARPHICPL.TXT' if name=='hanzi-writer-data' else 'LICENSE.md' if name=='vite' else 'LICENSE'),name+'.txt')]
        record(name,version,files)
    # TTS models are only used to prepare media and are not bundled.
    for model,path in (('kokoro-multi-lang-v1_0','LICENSE'),('matcha-icefall-zh-baker','README.md')):
        src=ROOT/'.work'/model/path
        if src.is_file():keep(src,model+'.txt')
    (OUT/'README.md').write_text('\n'.join(index)+'\n',encoding='utf8')
    print(len(index)-4,'entries')
if __name__=='__main__':main()

