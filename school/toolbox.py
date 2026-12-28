"""Course-only dictionary for the free study route.

The caller checks whether a lookup is allowed before requesting this catalog.
No family word lists, exercise payloads, solutions or AI history are included.
"""
from __future__ import annotations

import json
from functools import lru_cache

from .storage import BASE


# Start each word family with contrasting, complete examples. Looking up a
# word can then select the right reading without guessing from a single glyph.
CONTRASTS = {
    '教': '教书 教室', '没': '没有 淹没', '种': '种花 种子', '得': '跑得快 得到 得去',
    '行': '行人 一行 银行', '场': '广场 一场雨', '转': '转身 转动', '都': '都是 首都',
    '好': '友好 爱好', '干': '干活 干净', '分': '分别 水分', '更': '更加 更换',
    '号': '口号 号叫', '当': '当时 上当', '斗': '北斗星 斗牛', '觉': '睡觉 感觉',
    '铺': '店铺 铺路', '盛': '茂盛 盛饭', '似': '似的 相似', '朝': '朝阳 朝向',
    '啊': '好美啊 啊，真美', '的': '我的 的确 目的', '发': '出发 头发', '漂': '漂浮 漂亮',
    '炸': '爆炸 炸鱼', '倒': '倒水 倒下', '圈': '圆圈 羊圈', '重': '重新 重量',
    '扇': '扇子 扇风', '喝': '喝水 喝彩', '量': '重量 测量', '尽': '用尽 尽管',
    '扫': '扫地 扫帚', '待': '等待 待着', '难': '困难 灾难',
    '长': '长短 长大', '为': '为了 以为', '只': '一只 只有', '数': '数字 数星星',
    '空': '天空 空地', '乐': '快乐 音乐', '着': '看着 着火', '了': '为了 了解',
    '少': '多少 少年', '中': '中间 中奖', '和': '和平 和面 暖和', '看': '看见 看守',
    '还': '还有 还书', '背': '背包 后背', '便': '方便 便宜', '弹': '弹琴 子弹',
    '假': '真假 节假日', '相': '相信 照相', '正': '正月 正好', '兴': '兴旺 高兴',
    '撒': '撒种 撒娇',
}

NOTES = {
    '没有': '书包里没有水。', '淹没': '河水把小桥淹没了。',
    '教书': '老师教我们读书。', '教室': '上课的地方。',
    '一行': '写了一行字。', '行人': '路上走着的人。', '银行': '可以存钱的地方。',
    '跑得快': '小兔跑得快。', '得到': '我得到一朵小红花。', '得去': '时间到了，我得去上学。',
    '种子': '一颗小种子。', '种花': '我和妈妈一起种花。',
    '公园': '有花草树木，可以散步。', '圆形': '像钟面一样圆。', '花园': '种花的园子。',
    '朝阳': '早晨的太阳。', '朝向': '窗户朝向南边。', '重量': '这袋米有多重？',
    '测量': '拿尺子量一量。', '节假日': '放假的日子。', '首都': '北京是我国的首都。',
    '都是': '我们都是好朋友。', '一场雨': '昨天下了一场雨。',
    '广场': '大家在广场上跳舞。', '长大': '长得更高、更大。', '长短': '比一比铅笔的长度。',
    '转动': '风车不停地转。', '转身': '转过身去。', '漂浮': '小船漂在水面上。',
    '漂亮': '这条裙子真好看。', '喝彩': '大声叫好。', '羊圈': '养羊的地方。',
    '睡觉': '晚上要按时睡觉。', '感觉': '我感觉有点冷。', '扫帚': '用来扫地的工具。',
}


@lru_cache(maxsize=1)
def _assets():
    return json.loads((BASE / 'content/toolbox.json').read_text('utf8'))


def _english(items):
    senses, examples = {}, []
    for item in items.values():
        lesson = item.get('lesson', '')
        if not lesson.startswith('e') or item.get('kind') != 'speak':
            continue
        skill = item['skill']
        if skill not in ('随身词卡', '单词跟读', '句子跟读'):
            continue
        for clip in item['audio']:
            text, zh = clip['text'], clip['translation']
            entry = dict(text=text, translation=zh, src=clip['src'], lesson=lesson)
            if skill == '句子跟读':
                examples.append(entry)
                continue
            key = (text, zh)
            row = senses.setdefault(key, dict(entry, picture='', lessons=[]))
            if lesson not in row['lessons']:
                row['lessons'].append(lesson)
            if skill == '随身词卡':
                row['lesson'] = lesson
            picture = item.get('pictures', {}).get(zh)
            if picture:
                row['picture'] = picture
    additions = _assets().get('english', {})
    for (text, zh), row in senses.items():
        extra = additions.get(f'{text}:{zh}', additions.get(text))
        if extra:
            row['example'] = dict(extra, lesson=row['lesson'])
    return list(senses.values()), examples


def _chinese(pack, lesson_ids):
    static = _assets()
    words = {}
    chars = {
        c: dict(strokes=n, classes=[], readings=[], examples=[])
        for c, n in static['strokes'].items()
    }
    for c, py in static['additional'].items():
        chars[c]['readings'].append(py)
    for groups in pack['characters'].values():
        for row in groups:
            # Keep both lessons in a joint poetry or fable assignment together.
            ids = [lesson_ids[code] for code in row['codes']]
            for kind in ('read', 'write', 'poly'):
                for c, py in row[kind].items():
                    char = chars[c]
                    if py not in char['readings']:
                        char['readings'].append(py)
                    char['classes'].append(dict(id=ids[0], ids=ids, name=row['name'], kind=kind, py=py))
                    cue = row['cues'].get(c + ('*' if kind == 'poly' else ''))
                    if cue and cue not in char['examples']:
                        char['examples'].append(cue)
            for w, py in row['words'].items():
                words[w] = dict(py=py, src=row['sounds'][w], lessons=ids)
    for w, extra in static['extras'].items():
        words.setdefault(w, dict(extra, lessons=[]))
    for w, word in words.items():
        if w in NOTES:
            word['note'] = NOTES[w]
        for c in set(w):
            if c in chars and w not in chars[c]['examples']:
                chars[c]['examples'].append(w)
    for c, contrasts in CONTRASTS.items():
        if c not in chars:
            continue
        family = [w for w in contrasts.split() if w in words]
        char = chars[c]
        char['examples'] = list(dict.fromkeys(family + char['examples']))
        readings = [words[w]['py'].split()[w.index(c)] for w in family]
        char['readings'] = list(dict.fromkeys(readings + char['readings']))
    return chars, words


def catalog(store):
    """Build isolated, serializable response objects from the installed course."""
    pack = store.pack
    lessons = {
        key: {k: lesson[k] for k in ('code', 'title', 'book')}
        for key, lesson in pack['lessons'].items() if lesson['subject'] in ('c', 'e')
    }
    hanzi, words = _chinese(pack, {v['code']: k for k, v in lessons.items()})
    english, sentences = _english(pack['items'])
    return dict(lessons=lessons, hanzi=hanzi, words=words, english=english, sentences=sentences,
                syllables=dict(_assets().get('syllables', {})))
