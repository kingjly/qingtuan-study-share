"""Validate the free-study assets and their links without a family database."""
from collections import Counter
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from school.toolbox import catalog

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def data():
    pack = json.loads((ROOT / 'content/courses.json').read_text('utf8'))
    return catalog(SimpleNamespace(pack=pack))


def test_chinese_tables_and_pictures(data):
    hanzi, words, lessons = (data[k] for k in ('hanzi', 'words', 'lessons'))
    assert len([c for c in hanzi.values() if c['classes']]) == 1141
    classes = [v for char in hanzi.values() for v in char['classes']]
    assert Counter(v['kind'] for v in classes) == {'read':910, 'write':500, 'poly':35}
    assert len([w for w in words.values() if w['lessons']]) == 479
    for item in classes:
        assert item['ids'][0] == item['id']
        assert all(lessons[i]['book'] in ('ca','cb') for i in item['ids'])
    for ch, entry in hanzi.items():
        assert entry['readings'] and entry['examples'], ch
        assert all(ch in w and w in words for w in entry['examples'])
        assert all(py in data['syllables'] or py.isascii() for py in entry['readings'])
        glyph = ROOT / f'client/public/strokes/{ord(ch)}.json'
        g = json.loads(glyph.read_text('utf8'))
        assert len(g['medians']) == len(g['strokes']) == entry['strokes'] > 0
        if any(v['kind']=='poly' for v in entry['classes']):
            assert len(entry['readings']) >= 2
            for py in entry['readings']:
                assert any(words[w]['py'].split()[w.index(ch)]==py for w in entry['examples']
                           if w.index(ch)<len(words[w]['py'].split())), (ch,py)
    for w, entry in words.items():
        assert entry['py']
        assert all(c in hanzi for c in w if '一' <= c <= '鿿')
        assert all(lessons[i]['book'] in ('ca','cb') for i in entry['lessons'])


def test_examples_preserve_context(data):
    h, w = data['hanzi'], data['words']
    assert h['两']['strokes'] == 7
    assert h['两']['classes'][0]['kind'] == 'write'
    assert [c['kind'] for c in h['蝌']['classes']] == ['read']
    assert h['蝌']['classes'][0]['id'].startswith('ca0101-')
    assert '蝌蚪' in h['蝌']['examples']
    assert h['没']['readings'] == ['méi','mò']
    assert [w[term]['py'] for term in h['没']['examples'][:2]] == ['méi yǒu','yān mò']
    assert w['重量']['py'] == 'zhòng liàng'
    assert w['测量']['py'] == 'cè liáng'
    assert w['供给']['py'] == 'gōng jǐ'
    assert w['妈妈']['py'] == 'mā ma'
    assert w['哪儿']['py'] == 'nǎr'
    assert w['公园']['note'] != w['圆形']['note']


def test_english_and_media(data):
    english, lessons = data['english'], data['lessons']
    assert len({v['text'] for v in english}) == 163
    assert len({v['text'] for v in english if v['picture']}) == 84
    assert len(data['sentences']) == 72
    assert {r['translation'] for r in english if r['text']=='short'} == {'个子矮的','短的'}
    pumpkin, = [r for r in english if r['text']=='pumpkin']
    assert pumpkin['translation'] == '南瓜'
    assert lessons[pumpkin['lesson']]['title'] == 'Unit 4 Autumn'
    assert any(s['text']=='I see a pumpkin.' and s['lesson']==pumpkin['lesson'] for s in data['sentences'])
    for row in english + data['sentences']:
        assert row['text'] and row['translation'] and row['lesson'] in lessons
    for row in english:
        term = re.sub(r'[.!?,]', '', row['text']).lower()
        candidates = [row['example']] if 'example' in row else data['sentences']
        assert any(re.search(r"(?<![a-z])"+re.escape(term)+r"(?:s|es)?(?![a-z])",
                             s['text'].lower()) for s in candidates), term
    files = set(data['syllables'].values())
    files.update(row['example']['src'] for row in english if 'example' in row)
    files.update(row['src'] for row in english + data['sentences'] + list(data['words'].values()))
    for src in files:
        assert src.startswith('/media/') and src.endswith('.mp3')
        assert (ROOT / src[1:]).stat().st_size > 1000
    assert {f'/media/toolbox/{p.name}' for p in (ROOT/'media/toolbox').glob('*.mp3')} == {
        s for s in files if s.startswith('/media/toolbox')}
