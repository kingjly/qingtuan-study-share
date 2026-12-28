"""Optional build step. Only the rendered audio is required by the app."""
from pathlib import Path
import json,sys,argparse,re,os

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/".work"/"tools"))
import numpy as np
import sherpa_onnx as sherpa
import lameenc

def load_model(path,threads=4):
    k=sherpa.OfflineTtsKokoroModelConfig(
        model=str(path/"model.onnx"), voices=str(path/"voices.bin"),tokens=str(path/"tokens.txt"),
        lexicon=",".join([str(ROOT/"scripts/pronunciation.txt"),str(path/"lexicon-zh.txt"),str(path/"lexicon-us-en.txt")]))
    config=sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(kokoro=k,num_threads=threads,provider="cpu"), max_num_sentences=1)
    if not config.validate():raise ValueError("请核对 Kokoro 模型目录")
    return sherpa.OfflineTts(config)

def load_mandarin(model,script,threads):
    from mandarin import create_lexicon
    lex,encoded=create_lexicon(ROOT,script,model,ROOT/f'.work/mandarin-{os.getpid()}.txt')
    opts=sherpa.OfflineTtsMatchaModelConfig(acoustic_model=str(model/'model-steps-3.onnx'),
         vocoder=str(model.parent/'vocos-22khz-univ.onnx'),tokens=str(model/'tokens.txt'),lexicon=str(lex))
    config=sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(matcha=opts,num_threads=threads),max_num_sentences=1)
    if not config.validate():raise ValueError('请核对普通话模型目录')
    return sherpa.OfflineTts(config),encoded

def render(tts,dest,text,lang,voice=None,speed=None):
    text=re.sub('[“”《》]','',text)
    speed=speed or (0.87 if lang=='zh' else 0.90)
    sid=voice if voice is not None else (0 if lang=='zh' else 3)
    if lang=="en":
        if text in ("skate","read","skip","school","skirt","swim","small","short","shout"):
            sid=2 if voice is None else voice
            speed=.93
        if text=="queue up":
            sid=0 if voice is None else voice
            speed=.93
        if text in ("She's","He's","let's","don't"):
            sid=2 if voice is None else voice
            speed=1.04 if text in ("She's","He's") else .94
        if text=="We all like PE.":
            text="We all like P E."
            speed=.94
        else:
            text="P E" if text=="PE" else re.sub(r"\bPE\b","P, E",text)
    text=text.rstrip("，")
    if text[-1] not in ".!。？?！":text+=("。" if lang=="zh" else ".")
    a=tts.generate(text,sid=sid,speed=speed)
    wave=np.array(a.samples,dtype=np.float32)
    sr=a.sample_rate
    assert len(wave)>sr//6 and np.isfinite(wave).all(), (text,len(wave))
    peak=np.max(np.abs(wave))
    assert peak>0.005,(text,peak)
    nonzero=np.flatnonzero(np.abs(wave)>peak*0.007)
    wave=wave[max(0,nonzero[0]-int(sr*.075)):nonzero[-1]+int(sr*.16)]
    wave=np.pad(wave,(int(.12*sr),int(.20*sr)))
    pcm=(wave/peak*28900).astype('<i2').tobytes()
    enc=lameenc.Encoder()
    enc.set_channels(1)
    enc.set_in_sample_rate(sr)
    enc.set_quality(2)
    enc.set_bit_rate(96)
    data=enc.encode(pcm)+enc.flush()
    tmp=dest.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.replace(dest)
    return round(len(wave)/sr,2)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',type=Path,default=ROOT/'.work/matcha-icefall-zh-baker')
    ap.add_argument('--english',type=Path,default=ROOT/'.work/kokoro-multi-lang-v1_0')
    ap.add_argument('--only',help="仅重新生成文稿匹配正则的条目")
    ap.add_argument('--force',action="store_true")
    ap.add_argument('--threads',type=int,default=4)
    ap.add_argument('--part',type=int,default=0)
    ap.add_argument('--parts',type=int,default=1)
    args=ap.parse_args()
    script=json.loads((ROOT/'content/narration.json').read_text(encoding='utf-8'))
    lexicon=set()
    for lex in (args.english/'lexicon-us-en.txt',ROOT/'scripts/pronunciation.txt'):
        lexicon.update(l.split(' ',1)[0] for l in lex.read_text(encoding='utf8').splitlines())
    words={w for a in script.values() if a["lang"]=="en" for w in re.findall(r"[a-z]+(?:'[a-z]+)?",a["text"].lower())}
    if words-lexicon:raise ValueError("请先补充发音词典 "+str(sorted(words-lexicon)))
    dest=ROOT/'media'
    dest.mkdir(exist_ok=True)
    todo=[(dest/name,line) for i,(name,line) in enumerate(script.items()) if (args.force or not (dest/name).is_file()) and i%args.parts==args.part and (not args.only or re.search(args.only,line['text']))]
    if not todo:return
    for lang, model in [('en',args.english),('zh',args.model)]:
        batch=[(out,line) for out,line in todo if line['lang']==lang]
        if not batch: continue
        if lang=='en':
            tts=load_model(model,args.threads)
            encoded={}
        else:tts,encoded=load_mandarin(model,script,args.threads)
        for i,(out,line) in enumerate(batch,1):
            text=line['text']
            seconds=render(tts,out,encoded.get(text,text),lang)
            if lang=='zh':
                letters=len(re.findall('[一-鿿]',text))
                assert .115*letters<seconds<.65*letters+1.8,(text,seconds)
            print(i,len(batch),out.name,seconds,line['text'],flush=True)
        del tts
if __name__=="__main__":main()

