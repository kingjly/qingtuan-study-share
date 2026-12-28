"""Reproducible, no-network acceptance checks for the 1.5 measurement tool."""
import base64

import pytest

from school.media_ai import _UNCLEAR
from scripts import validate_media15 as bench


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail('unexpected HTTP request in this test')
    monkeypatch.setattr('httpx.HTTPTransport.handle_request', fail)
    monkeypatch.setattr('http.client.HTTPSConnection', fail)


@pytest.fixture
def folder(tmp_path):
    data = tmp_path / 'blind'
    assert bench.main(['init', str(data)]) == 0
    return data


def full_data():
    gold = {key: '' if group == 'noise' else '原始材料' for key, group in bench.CASES.items()}
    gold.update(math01='6×7', zh01='公圆', en01='pumkin', **{'voice-en01': 'It is nice.', 'voice-zh01': '十三。'})
    rows = {key: dict(status='ok' if value else 'rejected', text=value) for key, value in gold.items()}
    return dict(source='blind', expected=gold), rows


def test_template_and_score_are_offline(folder, capsys):
    manifest = bench.read_json(folder / 'manifest.json')
    assert len(manifest['expected']) == 170
    assert bench.main(['init', str(folder)]) == 2
    assert bench.main(['score', str(folder)]) == 1
    assert bench.main(['collect', str(folder), '--port', '8765', '--ids', 'math01']) == 2
    gold, pred = full_data()
    bench.write_json(folder / 'manifest.json', gold, create=False)
    bench.write_json(folder / 'existing.json', pred)
    assert bench.main(['score', str(folder), '--predictions', str(folder / 'existing.json')]) == 0
    assert '原始材料' not in capsys.readouterr().out


def test_all_group_thresholds_and_incomplete_results():
    gold, pred = full_data()
    for group, (_, total, threshold) in bench.GROUPS.items():
        for n in range(total - threshold):
            pred[f'{group}{n+1:02d}'] = dict(status='rejected', text='')
    report = bench.score(gold, pred)
    assert report['accepted']
    assert [r['hits'] for r in report['groups'].values()] == [38, 36, 36, 18, 18, 10]
    pred['math03'] = dict(status='rejected', text='')
    pred['voice-en05'] = dict(status='error')
    pred['noise02'] = dict(status='ok', text='虚构内容')
    report = bench.score(gold, pred)
    assert not report['accepted']
    assert report['groups']['math']['passed'] is False
    assert report['groups']['voice-en']['passed'] is None
    assert report['groups']['noise']['misses'] == ['noise02']


def test_auto_correction_is_error_and_semantics_need_review():
    gold, pred = full_data()
    pred['math01']['text'] = '6x7'
    pred['zh01']['text'] = '公园'
    pred['en01']['text'] = 'pumpkin'
    pred['voice-en01']['text'] = 'it is nice!'
    pred['voice-zh01']['text'] = '13'
    groups = bench.score(gold, pred)['groups']
    for group in bench.INK:
        assert groups[group]['misses'] == [group + '01']
    assert groups['voice-zh']['review'] == ['voice-zh01']
    assert groups['voice-en']['hits'] == 20
    pred['voice-zh01']['meaning'] = True
    assert bench.score(gold, pred)['accepted']
    pred['voice-zh01']['meaning'] = 'true'
    with pytest.raises(bench.Invalid):
        bench.score(gold, pred)
    assert bench._spoken('1.5') != bench._spoken('15')
    assert bench._spoken('a nice day') != bench._spoken('an ice day')


def test_synthetic_samples_do_not_count_as_real_acceptance(tmp_path):
    pytest.importorskip('miniaudio')
    first, second = tmp_path / 'example1', tmp_path / 'example2'
    for data in [first, second]:
        bench.initialize(data, smoke=True)
        assert len(list((data / 'samples').iterdir())) == 170
    assert (first / 'manifest.json').read_bytes() == (second / 'manifest.json').read_bytes()
    for key in bench.CASES:
        assert bench._sample(first, key) == bench._sample(second, key)
    gold = bench.read_json(first / 'manifest.json')
    assert gold['expected']['zh01'] == '公圆' and gold['expected']['en01'] == 'pumkin'
    pred = {k: dict(status='ok' if v else 'rejected', text=v) for k, v in gold['expected'].items()}
    result = bench.score(gold, pred)
    assert all(v['passed'] for v in result['groups'].values()) and not result['accepted']


class FakeApp:
    def __init__(self, **flags):
        self.caps = dict(remaining=5, handwriting=True, transcribe=True) | flags
        self.sent = []

    def get(self, path):
        data = {
            '/api/ping': dict(appVersion='1.5.0', service='qingtuan-study', needsSetup=False),
            '/api/gate': dict(state='ok', epoch='local', local=True),
            '/api/tutor/desk': self.caps,
        }[path]
        return Response(data)

    def post(self, path, *, json):
        self.sent.append((path, json))
        if path.endswith('recognize'):
            return Response(dict(text='字'))
        return Response(dict(detail=_UNCLEAR), status=503)


class Response:
    def __init__(self, body, status=200):
        self.status_code = status
        self.json = lambda: body


def test_only_selected_media_are_sent_to_app_never_manifest(folder):
    # Collector can work with the reference file put away.
    (folder / 'manifest.json').unlink()
    for key in ['noise01', 'zh01', 'math02']:
        bench.location(folder, key).write_bytes(b'SAMPLE')
    client = FakeApp()
    bench._collect(folder, ['zh01', 'noise01'], client)
    assert [item[0] for item in client.sent] == ['/api/assist/recognize', '/api/assist/transcribe']
    for path, body in client.sent:
        assert body['consent'] and set(body) <= {'epoch', 'data', 'consent', 'kind', 'lang'}
        assert base64.b64decode(body['data']) == b'SAMPLE'
    assert bench.load_predictions(folder) == {'zh01': {'status': 'ok', 'text': '字'},
                                              'noise01': {'status': 'rejected', 'text': ''}}
    with pytest.raises(bench.Invalid):
        bench._collect(folder, ['math02', 'zh01'], client)
    assert len(client.sent) == 2


def test_guard_budget_permissions_pending_and_paths(folder):
    bench.location(folder, 'zh01').write_bytes(b'SAMPLE')
    for client in (FakeApp(remaining=0), FakeApp(handwriting=False)):
        with pytest.raises(bench.Invalid):
            bench._collect(folder, ['zh01'], client)
        assert not client.sent
    with pytest.raises(bench.Invalid):
        bench.location(folder, '../outside')
    client = FakeApp()
    client.post = lambda *args, **kwargs: Response(dict(detail='private'), 503)
    with pytest.raises(bench.Invalid) as failure:
        bench._collect(folder, ['zh01'], client)
    assert 'private' not in str(failure.value)
    assert bench.load_predictions(folder)['zh01']['status'] == 'pending'
    with pytest.raises(bench.Invalid):
        bench._collect(folder, ['zh01'], client)


def test_collector_through_local_study_boundary(folder, monkeypatch):
    from test_media_ai import clip, ink
    from test_tutor import Home
    from test_access import device
    from school.router import FLASH
    from school.storage import compact, set_value

    home = Home(folder / 'local-app', monkeypatch)
    try:
        home.t.router.secret.write_bytes(b'synthetic-marker')
        monkeypatch.setattr(home.t.router, 'token', lambda: home.token)
        with home.s.store.connect(True, True) as db:
            cfg = dict(enabled=True, handwriting=True, transcribe=True, caps={FLASH: dict(image=True)})
            set_value(db, 'tutor.settings', compact(cfg))
        home.answer = lambda model, *_: compact(dict(text='公圆' if model == FLASH else '十三', clear=True))
        files = {'zh01': ink(), 'voice-zh01': clip(), 'noise01': clip('muted')}
        for key, raw in files.items():
            bench.location(folder, key).write_bytes(raw)
        client = device(home.app)
        try:
            bench._collect(folder, list(files), client)
        finally:
            client.close()
        rows = bench.load_predictions(folder)
        assert rows['zh01']['text'] == '公圆' and rows['voice-zh01']['text'] == '十三'
        assert rows['noise01']['status'] == 'rejected'
        assert home.profile()['used'] == 2
    finally:
        home.t.pool.shutdown()
        home.host.close()
        home.child.close()
