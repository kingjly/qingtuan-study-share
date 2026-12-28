"""Build the offline dictionary additions from the installed course and speech data.

Run after scripts/strokes.py. Speech synthesis is local and only needed if a
new pronunciation has no cached MP3. Never change the original course media.
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / '.work/tools'))
from pypinyin import lazy_pinyin, Style
from pypinyin.contrib.tone_convert import to_tone, to_tone3


# Use a complete word's reading, especially for light syllables and homographs.
# Entries in the textbook's own word table always take priority.
READINGS = {
    '供给': 'gōng jǐ', '重量': 'zhòng liàng', '暖和': 'nuǎn huo',
    '意思': 'yì si', '数星星': 'shǔ xīng xing', '漂亮': 'piào liang',
    '扫帚': 'sào zhou', '认识': 'rèn shi', '脑袋': 'nǎo dai',
    '嘴巴': 'zuǐ ba', '庄稼': 'zhuāng jia', '底下': 'dǐ xia',
    '舅舅': 'jiù jiu', '撒种': 'sǎ zhǒng', '清楚': 'qīng chu',
    '葡萄': 'pú tao', '葫芦': 'hú lu', '谢谢': 'xiè xie',
    '薄纸': 'báo zhǐ', '柴火': 'chái huo', '刺猬': 'cì wei',
    '风筝': 'fēng zheng', '扎风筝': 'zā fēng zheng', '擦干': 'cā gān',
    '猩猩': 'xīng xing', '骆驼': 'luò tuo', '狐狸': 'hú li',
    '一簇': 'yí cù', '豆腐': 'dòu fu', '蘑菇': 'mó gu',
    '烟囱': 'yān cong', '一幅画': 'yì fú huà', '好哩': 'hǎo li',
    '唉，真可惜': 'ài zhēn kě xī', '窟窿': 'kū long', '一盏灯': 'yì zhǎn dēng',
    '耷拉': 'dā la', '舒服': 'shū fu', '簸箕': 'bò ji', '玻璃': 'bō li',
    '一段': 'yí duàn', '得去': 'děi qù', '一只': 'yì zhī',
    '一年': 'yì nián', '朋友': 'péng you', '眼睛': 'yǎn jing',
    '量杯': 'liáng bēi', '扁担': 'biǎn dan', '甘蔗': 'gān zhè',
}


def pronounce(words):
    tones = json.loads((ROOT / 'content/mandarin.json').read_text('utf8'))
    for word in words:
        if word in READINGS:
            yield word, READINGS[word]
        elif word in tones:
            yield word, ' '.join(to_tone(part) for part in tones[word].split() if part != '/')
        else:
            yield word, ' '.join(lazy_pinyin(word, style=Style.TONE, errors='ignore'))


def render_new(batch):
    # Reuse the project's offline acoustic model. The small lexicon pins each
    # syllable independently, so words such as 没有 and 淹没 remain distinct.
    import sherpa_onnx as sherpa
    from narrate import render
    model = ROOT / '.work/matcha-icefall-zh-baker'
    tokens = {s.split()[0] for s in (model / 'tokens.txt').read_text('utf8').splitlines() if s.strip()}
    used = sorted({s for _, _, tones in batch for s in tones})
    assert not set(used) - tokens, set(used) - tokens
    table = {s: chr(0x5800 + i) for i, s in enumerate(used)}
    with tempfile.TemporaryDirectory(dir=ROOT / '.work') as tmp:
        lex = Path(tmp) / 'toolbox.txt'
        lex.write_text(''.join(f'{ch} {s}\n' for s, ch in table.items()), encoding='utf8')
        opts = sherpa.OfflineTtsMatchaModelConfig(
            acoustic_model=str(model / 'model-steps-3.onnx'),
            vocoder=str(model.parent / 'vocos-22khz-univ.onnx'),
            tokens=str(model / 'tokens.txt'), lexicon=str(lex))
        config = sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(
            matcha=opts, num_threads=2, provider='cpu'), max_num_sentences=1)
        assert config.validate()
        tts = sherpa.OfflineTts(config)
        for i, (path, word, tones) in enumerate(batch):
            seq = iter(tones)
            encoded = re.sub('[一-鿿]', lambda _: table[next(seq)], word)
            assert next(seq, None) is None
            duration = render(tts, path, encoded, 'zh')
            assert .1 * len(word) < duration < .7 * len(word) + 2, (word, duration)
            if not i % 100:
                print(i + 1, '/', len(batch), word, flush=True)


def english_samples(narration, media):
    from narrate import load_model, render
    saved = {v['text']: '/media/' + k for k,v in narration.items() if v['lang']=='en'}
    result, tts = {}, None
    for line in Path(__file__).with_name('toolbox_english.txt').read_text('utf8').splitlines():
        if line.startswith('#') or not line:
            continue
        words, text, translation = line.split('|')
        src = saved.get(text)
        if not src:
            name = hashlib.sha256(('en:' + text).encode()).hexdigest()[:16] + '.mp3'
            src = '/media/toolbox/' + name
            if not (media / name).exists():
                if tts is None:
                    tts = load_model(ROOT / '.work/kokoro-multi-lang-v1_0', threads=2)
                render(tts, media / name, text, 'en')
        for key in words.split(';'):
            result[key] = dict(text=text, translation=translation, src=src)
    return result


def data():
    pack = json.loads((ROOT / 'content/courses.json').read_text('utf8'))
    rows = sum(pack['characters'].values(), [])
    source = ROOT / 'client/node_modules/hanzi-writer-data'
    dest = ROOT / 'client/public/strokes'
    assert (dest / 'ARPHICPL.TXT').read_bytes() == (source / 'ARPHICPL.TXT').read_bytes()
    official = {w for row in rows for w in row['words']}
    cues = {w for row in rows for w in row['cues'].values()}
    extra = {w for line in Path(__file__).with_name('toolbox_examples.txt').read_text('utf8').splitlines()
             if not line.startswith('#') for w in line.split()}
    required = {c for row in rows for k in ('read', 'write', 'poly') for c in row[k]}
    chars = required | set(re.findall('[一-鿿]', ''.join(official | cues | extra)))
    strokes = {}
    for c in sorted(chars):
        path = dest / f'{ord(c)}.json'
        src = source / f'{c}.json'
        if not path.exists():
            shutil.copy2(src, path)
        assert src.read_bytes() == path.read_bytes()
        g = json.loads(path.read_text('utf8'))
        assert len(g['strokes']) == len(g['medians']) > 0
        strokes[c] = len(g['strokes'])
    narration = json.loads((ROOT / 'content/narration.json').read_text('utf8'))
    recordings = {row['text']: '/media/' + file for file, row in narration.items() if row['lang'] == 'zh'}
    tones = json.loads((ROOT / 'content/mandarin.json').read_text('utf8'))
    media = ROOT / 'media/toolbox'
    media.mkdir(exist_ok=True)
    groups, batch = {}, []
    for w, py in pronounce(sorted((cues | extra) - official)):
        assert len(py.split()) == len(re.findall('[一-鿿]', w)), (w, py)
        sounds = [to_tone3(s).replace('ü','v') for s in py.split()]
        if w in recordings and tones[w].split() == sounds:
            src = recordings[w]
        else:
            name = hashlib.sha256(f'{w}:{py}'.encode()).hexdigest()[:16] + '.mp3'
            src = '/media/toolbox/' + name
            if not (media / name).exists():
                batch.append((media / name, w, sounds))
        groups[w] = {'py': py, 'src': src}
    extra_chars = {c: lazy_pinyin(c, style=Style.TONE)[0] for c in sorted(chars - required)}
    extra_chars['子'] = 'zǐ'
    # Share a single demonstration between homophones. Light syllables need
    # context, so their play button will use a word instead of a single sound.
    from school.toolbox import CONTRASTS
    examples = {w: entry['py'] for w, entry in groups.items()}
    examples.update({w: py for row in rows for w, py in row['words'].items()})
    single = {py for row in rows for k in ('read', 'write', 'poly') for py in row[k].values()}
    single.update(extra_chars.values())
    for c, phrase in CONTRASTS.items():
        single.update(examples[w].split()[w.index(c)] for w in phrase.split())
    syllables = {}
    for py in sorted(single):
        token = to_tone3(py).replace('ü', 'v')
        if not token[-1].isdigit():
            continue
        name = hashlib.sha256(f'py:{token}'.encode()).hexdigest()[:16] + '.mp3'
        syllables[py] = '/media/toolbox/' + name
        if not (media / name).exists():
            batch.append((media / name, '音', [token]))
    print(len(strokes), 'characters;', len(groups), 'extra words;', len(batch), 'new recordings', flush=True)
    if batch:
        render_new(batch)
    (ROOT / 'content/toolbox.json').write_text(
        json.dumps(dict(strokes=strokes, extras=groups, additional=extra_chars, syllables=syllables,
                        english=english_samples(narration, media)),
                   ensure_ascii=False, indent=1) + '\n', encoding='utf8')


if __name__ == '__main__':
    data()
