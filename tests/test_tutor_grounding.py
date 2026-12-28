"""End-to-end checks with synthetic family records and shipped curriculum only."""
import json
from collections import Counter

from fastapi import HTTPException
import pytest

from school.skill_bank import TOPICS
from school.tutor_content import (
    Item, as_card, cloud_blocked, generation, generation_issue, issues, matching_topic,
    question_face, seed_rows,
)
from test_learning import family


@pytest.fixture
def setup(family):
    school, _ = family
    with school.store.connect(write=True) as c:
        for subject in 'cme':
            school.set_position(c, subject, school.ordered[subject][-1])
        yield school, c


def config(s, code, topic, **kw):
    return dict(lesson=s.bycode[code], topic=topic, lane='', scope='lesson', mode='mix',
                amount=5, tables=[], seed='offline-curriculum', seeded=True, request='') | kw


def row(prompt, answer, **kw):
    return Item(**(dict(num='1', prompt=prompt, kind='number', answer=answer, why='算式复算') | kw)).model_dump()


def test_all_local_upper_topics_use_original_ids_and_material(setup):
    s, c = setup
    for topic, (subject, *_) in TOPICS.items():
        cfg = config(s, subject+'a0101', topic, scope='topic', amount=12)
        seeds, _ = seed_rows(s, c, cfg)
        assert len(seeds) >= 12, topic
        assert len({question_face(v) for v in seeds}) == len(seeds)
        for v in seeds:
            card = as_card(s, v, cfg, {})
            assert card is s.training.bank.cards[v['src']]
            assert card.topic == topic and card.lesson.startswith(subject+'a')
            assert card.q.get('audio') == s.training.bank.cards[card.id].q.get('audio')


def test_original_listening_picture_reading_and_multi_part(setup):
    s, c = setup
    for code, topic, lane, field in [
        ('ea0401', 'listen', '听词选图', 'pictures'),
        ('ea0401', 'vocab', '看图认词', 'wordPicture'),
        ('ea0401', 'dialog', '连词成句', 'options'),
        ('ea0401', 'say', '单词跟读', 'audio'),
        ('ca0101', 'write', '词语听写', 'audio'),
        ('ca0102', 'chars', '多音字', 'fields'),
        ('ca0104', 'read', '找依据', 'fields'),
    ]:
        cfg = config(s, code, topic, lane=lane)
        seeds, _ = seed_rows(s, c, cfg)
        assert seeds and seeds[0]['figure'].startswith('题库原件')
        card = as_card(s, seeds[0], cfg, {})
        assert card.lane == lane and card.q[field]
        assert '/media/' not in json.dumps(seeds, ensure_ascii=False)
        with pytest.raises(HTTPException):
            as_card(s, seeds[0] | dict(answer='替换内容'), cfg, {})


def test_english_unit_never_reaches_next_lesson_or_leaks_paths(setup):
    s, c = setup
    s.set_position(c, 'e', s.bycode['ea0401'])
    cfg = config(s, 'ea0401', 'vocab', scope='unit', cloud=True)
    seeds, weak = seed_rows(s, c, cfg)
    assert cfg['scopeLessons'] == [s.bycode['ea0401']]
    text = generation(s, cfg, seeds, weak)
    assert all(word in text for word in ('Unit 4 Autumn', 'pumpkin', 'pear', 'These are apples.', 'Those are pears.'))
    assert all(word not in text for word in ('/media/', 'apple song', 'rabbit', 'fruit juice'))
    assert not generation_issue(s, cfg, row('把南瓜写成英文。', 'pumpkin', kind='open'), seeds)
    assert generation_issue(s, cfg, row('写成英文。', 'rabbit', kind='open'), seeds)
    s.set_position(c, 'e', s.bycode['ea0402'])
    seed_rows(s, c, cfg)
    assert cfg['scopeLessons'] == [s.bycode['ea0401'], s.bycode['ea0402']]


def test_chinese_recognition_and_dictation_do_not_share_goals(setup):
    s, c = setup
    cfg = config(s, 'ca0101', 'write', lane='看拼音写字')
    seeds, weak = seed_rows(s, c, cfg)
    sample = generation(s, cfg, seeds, weak)
    assert '认读字' in sample and '会写字' in sample and '小蝌蚪找妈妈' in sample
    assert generation_issue(s, cfg, row('看拼音写字。', '蝌', kind='open', body='kē　□蚪'), seeds)
    assert not generation_issue(s, cfg, row('看拼音写字。', '两', kind='open', body='liǎng　□只'), seeds)
    spoken = config(s, 'ca0101', 'chars', lane='看字认读')
    original = seed_rows(s, c, spoken)[0][0]
    assert generation_issue(s, cfg, original, seeds)


def test_learnt_tables_and_difficulty_are_enforced(setup):
    s, c = setup
    s.set_position(c, 'm', s.bycode['ma0403'])
    cfg = config(s, 'ma0403', 'times', scope='topic', tables=[6, 7, 8], lane='口诀求积', amount=9)
    seeds, _ = seed_rows(s, c, cfg)
    tables = Counter(as_card(s, v, cfg, {}).table for v in seeds[:9])
    assert tables == {6: 3, 7: 3, 8: 3}
    assert generation_issue(s, cfg, row('7 × 9 =', '63'), seeds)
    assert generation_issue(s, cfg, row('5 × 4 =', '20'), seeds)
    assert generation_issue(s, cfg, row('7 × □ = 42', '6'), seeds)
    assert generation_issue(s, cfg, row('37 + 26 =', '63'), seeds)
    assert not generation_issue(s, cfg, row('7 × 6 =', '42'), seeds)
    story = row('有6排座位，每排7个，一共多少个？', '42', why='6 × 7 = 42。', deep=True)
    assert not generation_issue(s, cfg, story, seeds)
    assert generation_issue(s, cfg | dict(mode='deep'), row('7 × 6 =', '42', deep=True), seeds)
    assert generation_issue(s, cfg | dict(mode='base'), story, seeds)
    with pytest.raises(HTTPException):
        seed_rows(s, c, cfg | dict(tables=[7, 9]))


def test_missing_factor_verified_and_isolated_from_product(setup):
    s, c = setup
    cfg = config(s, 'ma0401', 'times', scope='topic', tables=[7])
    seeds, _ = seed_rows(s, c, cfg)
    assert issues(row('□ × 7 = 43，方框里填几？', '6'))
    assert issues(row('42 = 7 × （　）', '7'))
    assert issues(row('□ × 0 = 0', '5'))
    assert not issues(row('7 × □ ＝ 42', '6'))
    assert not issues(row('42 = 7 × （　）', '6'))
    product = as_card(s, row('6×7=？', '42'), cfg, {})
    gap = as_card(s, row('□×7=42', '6', src=seeds[0]['src']), cfg, {})
    assert product.target != gap.target and product.lane == '口诀求积' and gap.lane == '补因数'
    assert product.table == gap.table == 7
    assert s.training.bank.targets[gap.target] and s.training.bank.targets[product.target]


def test_wrong_src_cannot_claim_mastery_and_order_is_not_new(setup):
    s, c = setup
    cfg = config(s, 'ca0101', 'phrase', lane='量词')
    seeds, _ = seed_rows(s, c, cfg)
    sample = next(v for v in seeds if not v['figure'])
    reverse = sample | dict(options=sample['options'][::-1])
    assert as_card(s, reverse, cfg, {}).id == sample['src']
    assert generation_issue(s, cfg, reverse | dict(src=''), seeds)
    with pytest.raises(HTTPException):
        as_card(s, reverse | dict(src=''), cfg, {})
    changed = reverse | dict(prompt='哪一个量词能搭配水？', options=['滴','册','辆'], answer='滴', why='一滴水。')
    assert as_card(s, changed, cfg, {}).target != s.training.bank.cards[sample['src']].target
    assert generation_issue(s, cfg, changed | dict(src='invented'), seeds)
    with pytest.raises(HTTPException):
        as_card(s, changed | dict(src='invented'), cfg, {})


def test_conditions_and_choice_uniqueness():
    assert issues(row('看图选出对应的物品。', '苹果', kind='choice', options=['苹果','梨']))
    assert issues(row('根据短文回答。', '梨', kind='open'))
    assert not issues(row('看图选出对应的物品。', '苹果', kind='choice', options=['苹果','梨'], figure='一只红苹果'))
    assert issues(row('选择正确选项。', 'A. pear', kind='choice', options=['A. pear','B、PEAR']))
    assert issues(row('选择正确选项。', "I’m Sam.", kind='choice', options=["I’m Sam.","I'm Sam."]))
    assert not issues(row('哪个单词表示梨？', 'pear', kind='choice', options=['pear','peach']))


def test_match_original_and_recognized_prompts(setup):
    s, c = setup
    for topic in TOPICS:
        original = s.training.bank.topics[topic][0]
        assert matching_topic(s, original.lesson, original.q, original.id) == dict(topic=topic, lane=original.lane)
    for k, text, t, lane in [
        ('ma0703', '37＋26＝', 'calc', '进位加'),
        ('ma0704', '52－27＝？', 'calc', '退位减'),
        ('ma0401', '□×7＝42', 'times', '补因数'),
        ('ma0401', '6×7＝', 'times', '口诀求积'),
        ('ma0402', '42÷7＝', 'divide', '口诀求商'),
        ('ca0101', '看拼音写词语。', 'write', '看拼音写词'),
        ('ca0102', '下列多音字分别怎么读？', 'chars', '多音字'),
        ('ea0401', '写出正确的英文单词。', 'vocab', ''),
    ]:
        assert matching_topic(s, s.bycode[k], dict(prompt=text)) == dict(topic=t, lane=lane)
    for topic, lane in [('listen',''), ('vocab','看图认词'), ('write','词语听写'), ('say','句子跟读')]:
        assert cloud_blocked(dict(topic=topic, lane=lane))
    assert not cloud_blocked(dict(topic='vocab', lane=''))


def test_cross_subject_and_open_numeric_outputs():
    cfg = dict(lesson='ma0104', topic='times', mode='mix')
    assert generation_issue(None, cfg, row('用因为和所以造句。', '因为天冷，所以穿棉衣。', kind='open'))
    assert not generation_issue(None, cfg, row('每人造句3次，有4人，一共造了几句？', '12'))
    assert issues(row('9 × 7 =', '62', kind='open', why='乘法'))
    assert not issues(row('9 × 7 =', '63', kind='open', why='七九六十三。'))
    assert not issues(row('9 × 7 =', '先算 10×7，再减去 7，得到 63。', kind='open'))

