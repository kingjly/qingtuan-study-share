"""The offline client must load even with unusual OS file associations."""
import mimetypes
import re

from school.storage import BASE
from school.web import create_app
from test_access import device


def test_static_formats_and_first_range(tmp_path, monkeypatch):
    app = create_app(tmp_path)
    with device(app) as host:
        # Registry additions on another PC must not break module loading under nosniff.
        mimetypes.init()
        for suffix in ('.html', '.js', '.css', '.svg', '.json', '.mp3'):
            monkeypatch.setitem(mimetypes.types_map, suffix, 'application/octet-stream')
        doc = host.get('/')
        assert doc.status_code == 200
        assert doc.headers['content-type'].lower() == 'text/html; charset=utf-8'
        assert 'no-store' in doc.headers['cache-control']
        script = re.search(r'src="(/assets/[^"]+\.js)"', doc.text).group(1)
        styles = re.search(r'href="(/assets/[^"]+\.css)"', doc.text).group(1)
        stroke = next((BASE / 'client/dist/strokes').glob('*.json')).name
        samples = [(script, 'text/javascript; charset=utf-8'), (styles, 'text/css; charset=utf-8'),
                   ('/river.svg', 'image/svg+xml'), ('/strokes/' + stroke, 'application/json')]
        for path, content_type in samples:
            response = host.get(path)
            assert response.status_code == 200 and response.content
            assert response.headers['content-type'].lower() == content_type
            assert response.headers['x-content-type-options'] == 'nosniff'
        voice = next((BASE / 'media').glob('*.mp3'))
        response = host.get('/media/' + voice.name, headers={'range': 'bytes=0-4095'})
        assert response.status_code == 206
        assert response.headers['content-type'] == 'audio/mpeg'
        assert response.headers['content-range'] == 'bytes 0-4095/' + str(voice.stat().st_size)
        assert response.content == voice.read_bytes()[:4096]
        assert host.get('/api/ping').headers['content-type'] == 'application/json'
        assert host.get('/absent.js').status_code == 404

