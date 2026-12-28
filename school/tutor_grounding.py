"""Match exercises to the shipped curriculum. Never infer a learning target from an LLM's source ID alone."""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata

from .skill_bank import TOPICS,identity


def normalize(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value)).casefold()).replace('’', "'")


def option_key(value):
    text = normalize(value)
    # Lettered choices may come from paper transcription. Ignore the label for duplicate detection.
    text = re.sub(r'^(?:[a-h][.、:]|\([a-h]\))(?=.)', '', text)
    return text


def question_face(item):
    return (normalize(item['prompt']), normalize(item.get('body', '')), normalize(item.get('figure', '')),
            tuple(sorted(option_key(x) for x in item.get('options', []))))


def in_scope(lesson, cfg):
    base = cfg['lesson']
    scope = cfg.get('scope', 'lesson')
    if scope == 'lesson':
        return lesson == base
    size = 4 if scope == 'unit' else 2
    return lesson[:size] == base[:size]


def cloud_blocked(cfg):
    lane = cfg.get('lane', '')
    if lane == '老师听写单':
        return '老师听写单属于家庭资料，请在专项训练中使用。'
    if cfg['topic'] == 'listen' or lane in (
        '词语听写', '看图说词', '看图认词', '听音辨词', '单词跟读', '句子跟读', '节奏跟读',
    ):
        return '这种练法需要原有录音或插图，请从本地题库选题。'
    return ''


def lesson_groups(s, ids):
    if not ids:
        return []
    codes = {s.lesson(k)['code'] for k in ids}
    # Some pairs of poems share one literacy sheet. Do not include untaught lesson groups.
    first = next(iter(ids))
    return [g for g in s.pack['characters'].get(first[:2], []) if max(g['codes']) in codes]


def language_material(s, lesson):
    """Only shipped lesson audio transcripts, no media URLs or family records."""
    page = s.lesson(lesson)
    words, sentences = {}, {}
    for ids in page['stages'].values():
        for key in ids:
            q = s.items[key]
            if q['kind'] != 'speak':
                continue
            for clip in q.get('audio', []):
                if clip.get('lang') != 'en' or not clip.get('text'):
                    continue
                target = words if q['skill'] in ('随身词卡', '单词跟读') else sentences
                label = clip['text'].strip()
                target.setdefault(label, clip.get('translation', ''))
    return words, sentences


def course_examples(s, lesson):
    page = s.lesson(lesson)
    data = dict(课次=page['title'], 单元=page['unit'], 主题=page['topic'], 目标=page['goal'])
    if lesson.startswith('c'):
        groups = lesson_groups(s, [lesson])
        if groups:
            group = groups[0]
            data.update(认读字=''.join(group['read']), 会写字=''.join(group['write']),
                        本课词语=dict(list(group['words'].items())[:16]))
    if lesson.startswith('e'):
        vocab, patterns = language_material(s, lesson)
        data.update(课内词汇=dict(list(vocab.items())[:16]), 句型=dict(list(patterns.items())[:8]))
    return data


@dataclass(frozen=True)
class Expression:
    left: int
    op: str
    right: int
    gap: str = ''

    @property
    def result(self):
        a, b = self.left, self.right
        if self.op == '÷' and (not b or a % b):
            return None
        return {'+': a + b, '-': a - b, '×': a * b, '÷': a // (b or 1)}[self.op]

    @property
    def answer(self):
        if self.gap == 'left':
            return self.left
        if self.gap == 'right':
            return self.right
        return self.result

    @property
    def table(self):
        if self.op == '×' and min(self.left, self.right) > 0:
            return max(self.left, self.right)
        if self.op == '÷' and self.result:
            return max(self.result, self.right)
        return 0

    @property
    def topic(self):
        return {'×': 'times', '÷': 'divide'}.get(self.op, 'calc')

    @property
    def lane(self):
        if self.op == '×':
            if self.gap:
                return '补因数'
            return '口诀求积' if self.table <= 9 else '两位数乘一位数'
        if self.op == '÷':
            if self.result is None:
                return '有余数除法'
            return '口诀求商' if self.table <= 9 else '两位数除以一位数'
        if self.gap:
            return '逆推与验算'
        a, b = self.left % 10, self.right % 10
        if self.op == '+':
            return '进位加' if a + b >= 10 else '加法'
        return '退位减' if a < b else '减法'

    @property
    def label(self):
        if self.op == '×':
            if self.gap:
                known = self.right if self.gap == 'left' else self.left
                return f'□ × {known} ＝ {self.result}'
            return f'{min(self.left, self.right)} × {max(self.left, self.right)}'
        if self.op == '÷':
            return f'{self.left} ÷ {self.right}'
        return self.lane


def math_text(text):
    return (normalize(text).replace('−', '-').replace('*', '×').replace('x', '×')
            .replace('/', '÷').replace('()', '□').replace('(□)', '□').replace('(?)', '□'))


def expression(text):
    """Recognise only unambiguous one-step expressions, including an explicitly missing factor."""
    text = math_text(text)
    text = re.sub(r'^(?:口算|计算|算一算|算出得数|填空)[:，,。]?', '', text)
    text = re.sub(r'[,。]?(?:方框|括号|□|空格)(?:内|里|中)?(?:应|应该)?填(?:几|多少|什么数)[?。]?$', '', text)
    text = text.rstrip('。?')
    m = re.fullmatch(r'(\d{1,4})([+\-×÷])(\d{1,4})(?:=□?)?', text)
    if m:
        return Expression(int(m[1]), m[2], int(m[3]))
    m = re.fullmatch(r'(\d{1,4})=((?:□×\d{1,2}|\d{1,2}×□))', text)
    if m:
        text = m[2] + '=' + m[1]
    m = re.fullmatch(r'(□|\d{1,2})×(□|\d{1,2})=(\d{1,4})', text)
    if not m or (m[1] == '□') == (m[2] == '□'):
        return None
    missing = 'left' if m[1] == '□' else 'right'
    known = int(m[2] if missing == 'left' else m[1])
    product = int(m[3])
    if not known or product % known:
        return Expression(-1, '×', known, 'left')
    factor = product // known
    if missing == 'left':
        return Expression(factor, '×', known, missing)
    return Expression(known, '×', factor, missing)


def practice_key(row):
    """Equivalent forms of a linked exercise do not count as a fresh question."""
    fact = expression(row.get('prompt', ''))
    if fact and not row.get('body') and not row.get('figure'):
        if fact.op == '×' and fact.gap:
            known = fact.right if fact.gap == 'left' else fact.left
            return identity('missing', known, fact.result)
        if not fact.gap and fact.op in ('+', '×'):
            return identity(fact.op, min(fact.left, fact.right), max(fact.left, fact.right))
        if not fact.gap:
            return identity(fact.op, fact.left, fact.right)
    return identity('item', *question_face(row))


def story_product(row):
    # A multiplication context can be matched to a requested table only when the explanation
    # supplies both operands, the prompt contains them and the numeric answer agrees.
    if not row['answer'].isdigit() or len(row['answer']) > 5:
        return None
    values = re.findall(r'\d+', math_text(row['prompt'] + ' ' + row['body']))
    for left, right in re.findall(r'(?<!\d)(\d)×(\d)(?!\d)', math_text(row['why'])):
        numbers = values.copy()
        if left not in numbers:
            continue
        numbers.remove(left)
        if right in numbers and int(left)*int(right) == int(row['answer']):
            return Expression(int(left), '×', int(right))
    return None


def matching_topic(s, lesson, q, item_id=''):
    """Classify a known item, a snapshot or a transcribed problem without consulting other pupils' work."""
    subject = (lesson or q.get('lesson') or '')[:1]
    bank = s.training.bank
    source = bank.cards.get(item_id or q.get('id'))
    if source and (not subject or source.lesson[0] == subject):
        return dict(topic=source.topic, lane=source.lane)
    prompt = str(q.get('prompt') or '')
    skill = str(q.get('skill') or q.get('tag') or '')
    content = ' '.join([skill, prompt, str(q.get('body') or '')])
    unit = s.lessons.get(lesson, {})
    course = unit.get('title', '') + ' ' + unit.get('topic', '')
    def pick(topic, lane=''):
        return dict(topic=topic, lane=lane if lane in bank.lanes.get(topic, ()) else '')
    if q.get('tutorSource') and q.get('tutorTopic') in TOPICS and TOPICS[q['tutorTopic']][0] == subject:
        return pick(q['tutorTopic'], q.get('tutorLane', ''))
    if subject == 'm' or not subject:
        expr = expression(prompt)
        if expr and expr.answer != -1:
            return pick(expr.topic, expr.lane)
        if re.search('补因数|补全乘法|□×|×□|缺少的因数', math_text(content)):
            return pick('times', '补因数')
        if re.search('乘法口诀|口诀求积|几个几|乘法算式|乘法列式', content):
            return pick('times', '口诀求积' if '口诀' in content else '看图与列式')
        if re.search('余数|余几|还剩几.*(?:袋|盘|盒)', content):
            return pick('divide', '有余数除法')
        if re.search('除法|平均分|每人分|装满几|求商|除数', content):
            return pick('divide', '口诀求商' if '商' in content else '平均分与列式')
        if re.search('规律|方向|面朝|图形|七巧板|拼图|数据|分类', content):
            lane = '找规律' if '规律' in content else '方向' if re.search('方向|面朝', content) else ''
            return pick('logic', lane)
        if re.search('购物|付钱|找回|价钱|几元|几角|多少钱', content):
            return pick('story', '购物')
        if re.search('几分|时针|时刻|长度|厘米|几米|时间', content):
            return pick('story', '长度与时间')
        if re.search('进位|退位|估算|笔算|加法|减法|口算|验算|连算', content):
            return pick('calc', '进位加' if '进位' in content else '退位减' if '退位' in content else '')
        if re.search('一共|还剩|多少|求和|几倍|应用题', content):
            return pick('story', '倍数关系' if '倍' in content else '')
        if re.search('乘法', course):
            return pick('times')
        if re.search('除法', course):
            return pick('divide')
        return pick('calc') if subject else dict(topic='', lane='')
    if subject == 'c':
        if re.search('默写|听写|看拼音.{0,4}写|写[出下].{0,5}(?:字|词)', content):
            lane = '词语听写' if '听写' in content else '看拼音写词' if '拼音' in content and '词' in content else ''
            return pick('write', lane)
        if re.search('多音字|语境辨音', content):
            return pick('chars', '多音字')
        if re.search('拼音|拼读|声母|韵母|声调|音节|读音|平翘舌|前后鼻音|字音', content):
            lane = next((x for x in bank.lanes['sound'] if x in content), '')
            return pick('sound', lane)
        if re.search('生字|识字|认读|偏旁|部首|字形|同音字|形近字|哪个字', content):
            return pick('chars', '偏旁与部首' if re.search('偏旁|部首', content) else '')
        if re.search('短文|阅读|课文|依据|文中|自然段|第几段', content):
            return pick('read')
        return pick('phrase', next((x for x in bank.lanes['phrase'] if x in content), ''))
    if subject == 'e':
        if q.get('listen') or re.search('听辨|听力|听录音|听一听|听句|听词|听音|听到', content):
            return pick('listen')
        if q.get('kind') == 'speak' or re.search('口语|跟读|朗读|说一说|演一演', content):
            return pick('say')
        if q.get('wordPicture') or re.search('单词|词义|拼写|看图认词|词汇', content):
            return pick('vocab')
        return pick('dialog', '连词成句' if '连词成句' in content else '')
    return dict(topic='', lane='')

