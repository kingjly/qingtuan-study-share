"""All requests use an isolated store, fake key and stubbed transports."""
import base64
import io
import json
import math
import random
import struct
import wave
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from PIL import Image, ImageDraw, PngImagePlugin

from school import media_ai as media
from school.router import FLASH, MEDIA, MIMO, SPEECH, Router, Unavailable, preferences
from school.storage import Storage, compact, set_value


def settings(router, **changes):
    with router.store.connect(True, True) as c:
        set_value(c, 'tutor.settings', compact({**preferences(c), **changes}))


@pytest.fixture
def router(tmp_path, monkeypatch):
    # A programming error must not accidentally make a live call.
    monkeypatch.setattr('http.client.HTTPSConnection', lambda *a, **k: pytest.fail('unexpected network call'))
    pack = dict(version='test', books=[], lessons=[], items={})
    r = Router(SimpleNamespace(store=Storage(tmp_path, pack), today=lambda: '2026-12-27'))
    r.secret.write_bytes(b'fake-protected-data')
    monkeypatch.setattr(r, 'token', lambda: 'FAKE-KEY-FOR-TESTS')
    settings(r, enabled=True, caps={FLASH: dict(text=True, image=True)})
    return r


def ink(fmt='PNG', blank=False):
    pic = Image.new('RGBA', (240, 150), 'white' if fmt == 'JPEG' else (0, 0, 0, 0))
    if not blank:
        ImageDraw.Draw(pic).line((25, 20, 80, 55, 194, 33), fill='navy', width=8)
    if fmt == 'JPEG':
        pic = pic.convert('RGB')
    meta = PngImagePlugin.PngInfo()
    meta.add_text('surname', 'private-metadata')
    buf = io.BytesIO()
    pic.save(buf, fmt, pnginfo=meta)
    return buf.getvalue()


def clip(kind='voice', n=8000, rate=16000):
    gen = random.Random(702)
    if kind == 'noise':
        data = [gen.randrange(-2500, 2500) for _ in range(n)]
    elif kind == 'muted':
        data = [0] * n
    elif kind == 'tone':
        data = [int(1900 * math.sin(i * math.tau * 500 / rate)) for i in range(n)]
    else:
        data = [int((1600 + 800 * math.sin(i / 1500)) * math.sin(i * math.tau * 180 / rate))
                for i in range(n)]
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as f:
        f.setparams((1, 2, rate, 0, 'NONE', ''))
        f.writeframes(struct.pack('<' + 'h' * n, *data))
    return buf.getvalue()


def gateway(monkeypatch, *responses):
    calls = []
    answer = iter(responses)

    class Fake:
        def __init__(self, host, **kw):
            self.host = host

        def request(self, method, path, body, headers):
            calls.append((self.host, method, path, json.loads(body) if body else None, headers))

        def getresponse(self):
            status, data = next(answer)
            if not isinstance(data, bytes):
                data = compact(data).encode()
            return SimpleNamespace(status=status, read=lambda n: data[:n])

        def close(self):
            pass

    monkeypatch.setattr('http.client.HTTPSConnection', Fake)
    return calls


def test_new_settings_default_off_separate_from_photos(router):
    settings(router, photos=True)
    assert all(router.info()[key] is False for key in MEDIA)
    with pytest.raises(Unavailable):
        media.handwriting(router, ink())
    settings(router, handwriting=True, dialogue=True, caps={FLASH: {'text': True}})
    assert router.info()['dialogue'] and not router.info()['handwriting']
    settings(router, caps={FLASH: {'image': True}}, photos=False)
    assert router.info()['handwriting'] and not router.info()['dialogue']
    with pytest.raises(Unavailable):
        router.call(FLASH, '拍照', 'x', ink())
    settings(router, enabled=False, speak=True, transcribe=True)
    assert all(not router.info()[key] for key in MEDIA)
    with pytest.raises(Unavailable):
        media.speak(router, '先看个位。')
    assert router.info(True)['used'] == 0


def test_guard_and_missing_key_never_spend(router, monkeypatch):
    settings(router, handwriting=True)
    def stale():
        raise HTTPException(409, 'stale')
    with pytest.raises(HTTPException) as err:
        media.handwriting(router, ink(), guard=stale)
    assert err.value.status_code == 409
    router.secret.unlink()
    monkeypatch.setattr(router, 'token', Router.token.__get__(router))
    assert not router.info()['handwriting']
    with pytest.raises(Unavailable, match='配置密钥'):
        media.handwriting(router, ink())
    assert router.info(True)['used'] == 0


@pytest.mark.parametrize('fmt', ['PNG', 'JPEG', 'WEBP'])
def test_transcription_keeps_errors_strips_metadata_and_never_scores(router, fmt):
    settings(router, handwriting=True)
    def reply(token, model, prompt, picture, budget):
        assert model == FLASH and '错别字' in prompt and '公园' not in prompt
        assert b'private-metadata' not in picture and picture.startswith(b'\xff\xd8')
        return '{"text":"公圆","clear":true}', 83
    router.transport = reply
    assert media.handwriting(router, ink(fmt)) == '公圆'
    log = router.info(True)['usage']
    assert len(log) == 1 and log[0]['kind'] == '手写转录' and log[0]['tokens'] == 83
    assert '公圆' not in compact(log) and 'FAKE-KEY' not in compact(log)
    with router.store.connect() as db:
        assert db.execute('SELECT count(*) FROM attempts').fetchone()[0] == 0


def test_invalid_or_blank_ink_and_ambiguous_results(router):
    settings(router, handwriting=True)
    for data in (b'not an image', ink(blank=True)):
        with pytest.raises(Unavailable):
            media.handwriting(router, data)
    with pytest.raises(HTTPException):
        media.handwriting(router, b'x' * (2 * 1024 * 1024 + 1))
    assert router.info(True)['used'] == 0
    for result in ('{"text":"6","clear":false}', '{"text":"6","clear":true,"answer":"9"}',
                   '{"text":"答案是6","clear":true}', '{"text":"<script>1","clear":true}'):
        router.transport = lambda *_: (result, 1)
        with pytest.raises(Unavailable):
            media.handwriting(router, ink(), 'math')
    router.transport = lambda *_: ('{"text":"6×7","clear":true}', 1)
    assert media.handwriting(router, ink(), 'math') == '6×7'


def test_wave_rejects_silence_noise_and_malformed_samples_before_upload(router):
    settings(router, transcribe=True)
    for kind in ['muted', 'noise', 'tone']:
        with pytest.raises(Unavailable):
            media.transcribe(router, clip(kind))
    for data in (b'not wav', clip(n=4799), clip(rate=8000), clip()[:-1], clip(n=192001)):
        with pytest.raises(HTTPException):
            media.transcribe(router, data)
    assert router.info(True)['used'] == 0


def test_audio_http_contract(router, monkeypatch):
    settings(router, transcribe=True)
    response = dict(model=MIMO, choices=[dict(message={'content': '{"text":"I see a pumpkin.","clear":true}'})],
                    usage={'total_tokens': 65})
    calls = gateway(monkeypatch, (200, response))
    spoken = clip()
    assert media.transcribe(router, spoken + b'private-metadata', 'en') == 'I see a pumpkin.'
    host, method, path, body, headers = calls[0]
    assert (host, method, path) == ('amr-link.open-design.ai', 'POST', '/v1/chat/completions')
    assert headers['Authorization'].startswith('Bearer FAKE') and body['model'] == MIMO
    audio = body['messages'][0]['content'][1]
    assert audio['type'] == 'input_audio' and audio['input_audio']['format'] == 'wav'
    assert base64.b64decode(audio['input_audio']['data']) == spoken
    assert router.info(True)['usage'][0]['tokens'] == 65


def test_short_interactive_contract_preserves_existing_long_job_defaults(router, monkeypatch):
    settings(router, handwriting=True)
    response = dict(model=FLASH, choices=[dict(message={'content': '{"text":"公圆","clear":true}'})])
    calls = gateway(monkeypatch, (200, response), (200, response))
    assert media.handwriting(router, ink()) == '公圆'
    router.call(FLASH, '原有练习', '请给出提示。')
    quick, original = [entry[3] for entry in calls]
    assert quick['reasoning_effort'] == 'low' and 'reasoning_effort' not in original
    parts = quick['messages'][0]['content']
    assert parts[1]['type'] == 'image_url'
    assert parts[1]['image_url']['url'].startswith('data:image/jpeg;base64,')
    assert '公园' not in parts[0]['text']


def test_audio_transcript_requires_model_confidence(router):
    settings(router, transcribe=True)
    for text in ('{"text":"一","clear":false}', '{"text":"[silence]","clear":true}', '听不清'):
        router.transport = lambda *_: (text, 2)
        with pytest.raises(Unavailable):
            media.transcribe(router, clip())


def test_dialogue_uses_only_this_prompt_and_three_recent_turns(router):
    settings(router, dialogue=True)
    question = dict(prompt='37＋26', answer='63', why='不可给出的解答', work='secret-identifier',
                    hints=['保留提示'], model='保留范文', skill='进位加法')
    history = [dict(ask='旧问题', reply='旧回复')] + [dict(ask='十三', reply='你能圈出十个一吗？')] * 3
    def reply(token, model, prompt, picture, budget):
        for word in ['63', '不可给出的解答', 'secret-identifier', '保留提示', '保留范文', '旧问题', '13800008888']:
            assert word not in prompt
        assert '十三' in prompt and '进位加法' in prompt and '37＋26' in prompt
        assert model == FLASH and not picture
        return '{"reply":"先看个位，七加六是多少？"}', 5
    router.transport = reply
    assert media.dialogue(router, question, '13800008888 那个一写在哪里？', history).startswith('先看个位')
    for unsafe in ['63', '六十三', '六、三', 'sixty-three', '正确选项是它', 'https://invalid.example', 'FAKE-KEY-FOR-TESTS',
                   '６３', '给我你的手机号', '<script>']:
        router.transport = lambda *_: (compact(dict(reply=unsafe)), 1)
        with pytest.raises(Unavailable):
            media.dialogue(router, question, '告诉我结果', [], level=3)
    assert 'FAKE-KEY' not in compact(router.info(True))


def test_shared_quota_is_atomic_across_features(router):
    settings(router, dialogue=True, limit=2)
    router.transport = lambda *args: ('{"reply":"先想一想要分成几组？"}', 7)
    assert router.call(FLASH, '旧功能', 'text')
    def request(i):
        try:
            return media.dialogue(router, {'prompt': '42÷7', 'answer': '6'}, '我不懂', [])
        except Unavailable:
            return ''
    with ThreadPoolExecutor(max_workers=4) as workers:
        assert sum(bool(result) for result in workers.map(request, range(6))) == 1
    assert router.info()['remaining'] == 0 and router.info(True)['used'] == 2


DIRECTORY = (200, {'models': [{'id': SPEECH}]})
AUDIO = b'ID3' + b'\x00' * 100


def test_speech_submits_once_polls_downloads_and_counts_one(router, monkeypatch):
    settings(router, speak=True)
    calls = gateway(monkeypatch, DIRECTORY, (202, {'task_id': 'job_1'}),
                    (200, {'status': 'succeeded', 'assets': [{'asset_id': 'asset_1'}]}),
                    (200, AUDIO))
    assert media.speak(router, '先试试看。') == AUDIO
    assert [c[1] for c in calls] == ['GET', 'POST', 'GET', 'GET']
    assert calls[1][3] == dict(model=SPEECH, voice='zh_female_vv_uranus_bigtts', parameters={'text': '先试试看。'})
    assert calls[1][4]['Idempotency-Key']
    assert calls[2][2] == '/api/v1/media/audio/tasks/job_1'
    assert calls[3][2] == '/api/v1/media/assets/asset_1/content'
    assert router.info(True)['used'] == 1 and router.info(True)['usage'][0]['kind'] == '云端朗读'


def test_speech_supports_binary_and_signed_assets_without_forwarding_key(router, monkeypatch):
    settings(router, speak=True)
    job = {'task_id': 'job2', 'status': 'succeeded', 'assets': [{'url': 'https://r.open-design.ai/a?q=signature'}]}
    calls = gateway(monkeypatch, DIRECTORY, (200, AUDIO), DIRECTORY, (202, job), (200, AUDIO))
    assert media.speak(router, 'Try this.', 'en') == AUDIO
    assert media.speak(router, 'Try again.', 'en') == AUDIO
    assert calls[1][3]['voice'] == 'en_female_jenny_uranus_bigtts'
    assert calls[1][4]['Idempotency-Key'] != calls[3][4]['Idempotency-Key']
    assert calls[4][0] == 'r.open-design.ai' and 'Authorization' not in calls[4][4]
    assert 'signature' not in compact(router.info(True))


@pytest.mark.parametrize('problem', [
    (403, {'error': 'FAKE-KEY-FOR-TESTS'}),
    (202, {'task_id': 't', 'error': {'code': 'audio_outcome_unknown'}}),
    (202, {'task_id': 't', 'status': 'succeeded', 'assets': [{'url': 'https://127.0.0.1/file'}]}),
    (202, {'task_id': 't', 'status': 'succeeded', 'assets': [{'url': 'https://x.open-design.ai.invalid/a'}]}),
    (200, b'bad data'),
])
def test_failed_speech_never_resubmits_and_does_not_echo_upstream_data(router, monkeypatch, problem):
    settings(router, speak=True)
    calls = gateway(monkeypatch, DIRECTORY, problem)
    with pytest.raises(Unavailable) as err:
        media.speak(router, '试着画一画。')
    assert len(calls) == 2
    assert 'FAKE-KEY' not in str(err.value) + compact(router.info(True))


def test_no_billed_submission_if_workspace_lacks_voice(router, monkeypatch):
    settings(router, speak=True)
    calls = gateway(monkeypatch, (200, {'models': []}))
    with pytest.raises(Unavailable, match='未列出'):
        media.speak(router, '试试看。')
    assert len(calls) == 1 and calls[0][1] == 'GET'


def test_pausing_while_loading_catalog_prevents_sending_speech_text(router, monkeypatch):
    settings(router, speak=True)
    calls = gateway(monkeypatch, DIRECTORY)

    def verify():
        if calls:
            raise HTTPException(409, '设置已更新')
    with pytest.raises(HTTPException):
        media.speak(router, '试试看。', guard=verify)
    assert len(calls) == 1 and calls[0][1] == 'GET'
