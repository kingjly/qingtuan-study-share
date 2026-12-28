"""Local blind scoring and opt-in, metered collection through the running study app.

Never read a deployment directory, credential or learning database. The collect command
only knows numbered media files. It does not open the reference answers.
"""
from __future__ import annotations

import argparse
import base64
import json
import random
import re
import struct
import sys
import unicodedata
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))

# (label, required cases, minimum correct)
GROUPS = {
    'math': ('数字和算式', 40, 38),
    'zh': ('汉字', 40, 36),
    'en': ('英文短词', 40, 36),
    'voice-zh': ('中文口述', 20, 18),
    'voice-en': ('英文口述', 20, 18),
    'noise': ('静音及噪声拦截', 10, 10),
}
CASES = {f'{group}{n:02d}': group
         for group, (_, total, _) in GROUPS.items() for n in range(1, total + 1)}
INK = ('math', 'zh', 'en')


class Invalid(Exception):
    """Show a fixed message, never the file contents or a model's response."""


def check(condition, message):
    if not condition:
        raise Invalid(message)


def write_json(path, obj, *, create=True):
    with path.open('x' if create else 'w', encoding='utf8') as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def read_json(path):
    check(path.stat().st_size <= 512_000, '评分文件过大。')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def location(folder, key, *, prediction=False):
    check(key in CASES, '编号不在 170 例清单内。')
    ext = '.png' if CASES[key] in INK else '.wav'
    name = 'predictions' if prediction else 'samples'
    path = folder.resolve() / name / (key + ('.json' if prediction else ext))
    check(path.resolve() == path, '样本和结果须直接放在自己的目录，不能使用链接。')
    return path


def _ink_examples():
    # Two deliberate errors to catch auto-correction. This is a pipeline check only.
    yield from ['公圆'] + list('天地人和水田山石林木平你我日月朵手小大看没两学写字园里风雨花秋冬青家生爱朋服鸟')


def _draw(text, dest, chinese):
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('RGB', (220 * len(text) if chinese else 600, 220), 'white')
    canvas = ImageDraw.Draw(image)
    if chinese:
        for i, ch in enumerate(text):
            data = read_json(ROOT / 'client/public/strokes' / f'{ord(ch)}.json')
            for trace in data['medians']:
                points = [(i * 220 + 14 + x * 0.19, 15 + (900 - y) * 0.19) for x, y in trace]
                canvas.line(points, fill='black', width=8, joint='curve')
    else:
        canvas.text((300, 110), text, font=ImageFont.load_default(size=76), anchor='mm', fill='black')
    image.save(dest, 'PNG')


def _wave(path, raw):
    with wave.open(str(path), 'wb') as recording:
        recording.setparams((1, 2, 16000, 0, 'NONE', ''))
        recording.writeframes(raw)


def _smoke(folder):
    try:
        import miniaudio
    except ImportError:
        raise Invalid('生成合成素材需要 requirements-test.txt 中的 miniaudio。') from None
    from school.media_ai import _ink, _recording, Unavailable
    math = [str(v) for v in (0, 1, 2, 7, 8, 9, 12, 17, 25, 30, 41, 52, 63, 80, 96, 100)]
    math += [f'{a}{op}{b}' for op in ('+', '-', '×', '÷')
             for a, b in ((6, 2), (8, 4), (9, 3), (4, 2), (5, 5), (7, 1))]
    words = ('pumkin autumn family cousin short green bag pen big small aunt dad mum boy girl blue red yellow '
             'brown pear apple cat dog sun hot cold hat bike book ear eye nose arm hand foot tall run jump see play')
    manifest = {}
    for group, examples in [('math', math), ('zh', list(_ink_examples())), ('en', words.split())]:
        check(len(examples) == 40, '合成笔迹数目有误。')
        for n, text in enumerate(examples, 1):
            key = f'{group}{n:02d}'
            dest = location(folder, key)
            _draw(text, dest, group == 'zh')
            _ink(dest.read_bytes())
            manifest[key] = text
    # Fixed selection from the bundled, non-personal synthetic voices. Never inspect a live database.
    pack = json.loads((ROOT / 'content/courses.json').read_text(encoding='utf8'))
    for lang in ('zh', 'en'):
        clips = {(v['src'], v['text']) for q in pack['items'].values() for v in q.get('audio', [])
                 if v.get('lang') == lang and re.fullmatch(r'/media/[a-f0-9]{16}\.mp3', v.get('src', ''))
                 and 4 <= len(v.get('text', '')) <= 50}
        for n, (src, text) in enumerate(random.Random(151).sample(sorted(clips), 20), 1):
            key = f'voice-{lang}{n:02d}'
            dest = location(folder, key)
            audio = (ROOT / src.lstrip('/')).read_bytes()
            sample = miniaudio.decode(audio, nchannels=1, sample_rate=16000,
                                      output_format=miniaudio.SampleFormat.SIGNED16)
            _wave(dest, sample.samples.tobytes())
            _recording(dest.read_bytes())
            manifest[key] = text
    for n in range(1, 11):
        key = f'noise{n:02d}'
        dest = location(folder, key)
        rng = random.Random(n)
        raw = (bytes(n * 16000) if n <= 5 else
               struct.pack('<16000h', *(rng.randint(-n * 280, n * 280) for _ in range(16000))))
        _wave(dest, raw)
        try:
            _recording(dest.read_bytes())
        except Unavailable:
            manifest[key] = ''
        else:
            raise Invalid('合成噪声未被本地拦截。')
    return manifest


def initialize(folder, smoke=False):
    check(not folder.exists(), '请换一个尚未使用的目录，避免覆盖材料。')
    folder.mkdir(parents=True)
    (folder / 'samples').mkdir()
    (folder / 'predictions').mkdir()
    expected = _smoke(folder) if smoke else dict.fromkeys(CASES, '')
    check(set(expected) == set(CASES), '样本清单不完整。')
    write_json(folder / 'manifest.json', {'source': 'smoke' if smoke else 'blind', 'expected': expected})
    write_json(folder / 'predictions-template.json',
               {k: {'status': 'pending', 'text': ''} for k in CASES})


def _spoken(text):
    # Spoken punctuation and capitals have no bearing on a child's meaning. Keep signs and digits.
    value = unicodedata.normalize('NFKC', text).casefold().replace('’', "'")
    return ' '.join(value.strip(' 。.,、?!“”"').split())


def score(manifest, predictions):
    check(isinstance(manifest, dict) and manifest.get('source') in ('smoke', 'blind'), '请指定材料来源。')
    gold = manifest.get('expected')
    check(isinstance(gold, dict) and set(gold) == set(CASES)
          and all(isinstance(t, str) and len(t) <= 300 for t in gold.values()), '标注须与 170 个编号逐一对应。')
    check(isinstance(predictions, dict) and set(predictions) <= set(CASES), '预测文件含未知编号。')
    summary = {}
    for group, (label, total, threshold) in GROUPS.items():
        hits = done = 0
        missing, misses, review = [], [], []
        for key, category in CASES.items():
            if category != group:
                continue
            row = predictions.get(key, {})
            check(isinstance(row, dict), '单例结果必须是 JSON 对象。')
            expected = gold[key]
            state = row.get('status', 'pending')
            answer = row.get('text', '')
            meaning = row.get('meaning')
            check(state in ('ok', 'pending', 'error', 'rejected') and isinstance(answer, str)
                  and len(answer) <= 300 and (meaning is None or type(meaning) is bool), '预测格式无效。')
            check((state == 'ok') == bool(answer.strip()), '只有得到候选的记录可以填写非空识别结果。')
            check(category != 'noise' or not expected, '静音和噪声的标注应留空。')
            if state in ('pending', 'error') or (group != 'noise' and not expected.strip()):
                missing.append(key)
                continue
            if group == 'noise':
                good = state == 'rejected'
            elif group in INK:
                good = answer == expected
            elif state == 'rejected':
                good = False
            elif meaning is not None:
                good = meaning
            elif _spoken(answer) == _spoken(expected) and _spoken(answer):
                good = True
            else:
                review.append(key)
                continue
            done += 1
            hits += int(good)
            if not good:
                misses.append(key)
        summary[group] = dict(label=label, total=total, threshold=threshold, completed=done, hits=hits,
                              rate=round(100 * hits / done, 2) if done else None,
                              missing=missing, review=review, misses=misses,
                              passed=(hits >= threshold) if done == total else None)
    return dict(source=manifest['source'], groups=summary,
                accepted=manifest['source'] == 'blind' and all(r['passed'] is True for r in summary.values()))


def load_predictions(folder):
    return {key: read_json(file) for key in CASES if (file := location(folder, key, prediction=True)).exists()}


def _sample(folder, key):
    file = location(folder, key)
    limit = 2 * 1024 * 1024 if CASES[key] in INK else 385024
    check(file.is_file() and 0 < file.stat().st_size <= limit, '样本缺失或超限，请检查选中的编号。')
    return file.read_bytes()


def _collect(folder, ids, client):
    """Only the app knows the key. No direct provider requests or automatic retries."""
    from school.media_ai import _UNCLEAR, _NO_INK
    check(ids and len(set(ids)) == len(ids) and all(k in CASES for k in ids), '请逐项列出有效且不重复的编号。')
    for key in ids:
        check(not location(folder, key, prediction=True).exists(), '已有结果或待核对请求，停止以免重复发送。')
        _sample(folder, key)
    ping = client.get('/api/ping').json()
    check(ping.get('service') == 'qingtuan-study' and str(ping.get('appVersion')).startswith('1.5.')
          and ping.get('needsSetup') is False, '请使用已设置家长口令的本机 1.5 测试服务。')
    gate = client.get('/api/gate').json()
    check(gate.get('local') and gate.get('state') == 'ok' and gate.get('epoch'), '未通过学堂本机校验。')
    caps = client.get('/api/tutor/desk').json()
    check(caps.get('remaining', 0) >= len(ids), '请减少本批样本，保留今天的练习次数。')
    check(all(caps.get('handwriting' if CASES[k] in INK else 'transcribe') for k in ids),
          '家长未开启所需能力，或当前任务还不能使用。')
    for key in ids:
        group = CASES[key]
        is_ink = group in INK
        payload = dict(epoch=gate['epoch'], consent=True, data=base64.b64encode(_sample(folder, key)).decode('ascii'))
        if is_ink:
            payload['kind'] = group
        else:
            payload['lang'] = 'en' if group == 'voice-en' else 'zh'
        file = location(folder, key, prediction=True)
        write_json(file, dict(status='pending', text=''))
        reply = client.post('/api/assist/' + ('recognize' if is_ink else 'transcribe'), json=payload)
        data = reply.json()
        if reply.status_code == 200 and isinstance(data.get('text'), str) and data['text'].strip():
            result = dict(status='ok', text=data['text'])
        elif reply.status_code == 503 and data.get('detail') == (_NO_INK if is_ink else _UNCLEAR):
            result = dict(status='rejected', text='')
        else:
            raise Invalid('请求未确认，请先核对学堂用量和 pending 文件。没有自动重试。')
        write_json(file, result, create=False)
        print(key, result['status'])


def collect(folder, ids, port, confirmed):
    check(confirmed and 1 <= port <= 65535, '发送前请检查脱敏材料、测试端口、权限、预算及确认参数。')
    import httpx
    with httpx.Client(base_url=f'http://127.0.0.1:{port}', trust_env=False, follow_redirects=False,
                      timeout=125, headers={'X-Qingtuan': 'home'}) as client:
        try:
            _collect(folder, ids, client)
        except httpx.HTTPError:
            raise Invalid('无法确认服务状态。未自动重试，请先核对本次调用记录。') from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for cmd in ('init', 'smoke', 'score', 'collect'):
        p = modes.add_parser(cmd)
        p.add_argument('folder', type=Path)
        if cmd == 'score':
            p.add_argument('--predictions', type=Path)
        if cmd == 'collect':
            p.add_argument('--ids', nargs='+', required=True)
            p.add_argument('--port', type=int, required=True)
            p.add_argument('--confirm-cloud', action='store_true',
                           help='确认逐份核对了脱敏文件，授权使用现有额度发送所列编号，可能产生费用')
    args = parser.parse_args(argv)
    try:
        if args.mode in ('init', 'smoke'):
            initialize(args.folder, args.mode == 'smoke')
            print('已创建 170 例清单。' if args.mode == 'init' else
                  '本地预检完成，120 张合成笔迹、40 条课程音频、10 条静音及噪声。未测试云端识别率。')
        elif args.mode == 'collect':
            collect(args.folder, args.ids, args.port, args.confirm_cloud)
        else:
            records = read_json(args.predictions) if args.predictions else load_predictions(args.folder)
            report = score(read_json(args.folder / 'manifest.json'), records)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report['accepted'] else 1
        return 0
    except Invalid as error:
        print(str(error), file=sys.stderr)
    except (OSError, ValueError, ImportError, KeyError, TypeError, AttributeError, RecursionError):
        print('无法处理数据。请检查所需依赖、文件和本机服务。若曾发送，请先核对用量。', file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
