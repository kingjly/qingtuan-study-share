"""Store a runnable source & built asset snapshot without child records or developer caches."""
from __future__ import annotations
import sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]

def snapshot(target):
    paths=['school','curriculum','content','media','scripts','tests','docs','client/src','client/public','client/dist',
           'client/package.json','client/package-lock.json','client/tsconfig.json','client/index.html','client/vite.config.ts',
           'requirements.txt','requirements-build.txt','requirements-test.txt','requirements-speech.txt','README.md','.gitignore','launcher.py','家庭使用指南.html','NOTICE.md','tools']
    target.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in paths:
            d=root/p
            if not d.exists():continue
            for item in sorted(d.rglob('*')) if d.is_dir() else [d]:
                rel=item.relative_to(root)
                if '__pycache__' in rel.parts or 'tutor-images' in rel.parts or item.suffix in ('.db','.log','.sqlite3','.pyc','.dpapi','.new','.env') or item.is_dir():continue
                z.write(item,rel.as_posix())
    with zipfile.ZipFile(target) as z:
        assert not z.testzip()
        assert 'client/dist/index.html' in z.namelist()
        print(target, len(z.namelist()), 'files', target.stat().st_size)
if __name__=="__main__":
    snapshot(root/'release'/sys.argv[1])

