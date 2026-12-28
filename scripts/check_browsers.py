"""Run the desktop, emulated tablet and phone flows in separate, fresh browsers."""
from __future__ import annotations
import argparse,os,sys,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TESTS=['flow','activities','family','network','revision','navigation','literacy','autumn','training']
ENGINES=['chromium','webkit','firefox']
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--engine',nargs='+',choices=ENGINES,default=ENGINES)
    p.add_argument('--flow',nargs='+',choices=TESTS,default=TESTS)
    p.add_argument('--out',type=Path,default=ROOT/'.work/browsers')
    args=p.parse_args()
    errors=[]
    total=0
    d=args.out.resolve()
    d.mkdir(exist_ok=True,parents=True)
    for e in args.engine:
        for flow in args.flow:
            name=f'{e}-{flow}'
            total+=1
            cmd=[sys.executable,str(ROOT/'tests'/f'browser_{flow}.py'),'--engine',e,
                '--screens',str(d/e)]
            if flow=='activities':cmd.append('--lower')
            try:
                with (d/(name+'.log')).open('wb') as f:
                    print('START',name,flush=True)
                    result=subprocess.run(cmd,env=dict(os.environ,PYTHONUTF8='1'),cwd=ROOT,
                                  stdout=f,stderr=subprocess.STDOUT,timeout=210)
                if result.returncode:errors.append(name)
            except subprocess.TimeoutExpired:
                errors.append(name)
            print('FAIL' if name in errors else 'PASS',name,flush=True)
    print(f'{total-len(errors)}/{total}',errors,flush=True)
    return int(bool(errors))

if __name__=='__main__':raise SystemExit(main())

