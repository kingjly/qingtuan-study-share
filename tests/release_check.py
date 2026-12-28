"""Check our own release archives using only the Python standard library and the app requirements."""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
NAME = '青团学堂'
ARCHIVE = NAME + '-Windows-x64.zip'
SOURCE = NAME + '-源码.zip'


def inspect_zip(archive: ZipFile, *, source=False):
    paths = archive.namelist()
    assert len({path.casefold() for path in paths}) == len(paths)
    refuse = {'.work', '.git', 'node_modules', '.venv', '__pycache__', 'tutor-images', 'backups', '.pytest_cache'}
    for path in paths:
        rel = PurePosixPath(path)
        assert rel.parts and not rel.is_absolute() and '..' not in rel.parts, path
        assert '\\' not in path and ':' not in path and refuse.isdisjoint(rel.parts), path
        assert not path.lower().endswith(('.log', '.pyc', '.sqlite3', '.sqlite', '.db', '.onnx', '.env', '.dpapi', '.new',
                                             '-shm', '-wal', 'running.json', 'startup-error.txt')), path
        if source:
            assert rel.suffix not in ('.exe', '.dll', '.pyd')
        else:
            assert rel.parts[0] == NAME
    assert archive.testzip() is None
    return set(paths)


def check_links(folder: Path):
    for doc in [*folder.glob('*.md'), *(folder / 'docs').rglob('*.md'),
                folder / 'curriculum/baseline/README.md', folder / 'tools/licenses/README.md']:
        for url in re.findall(r'\]\(([^)]+)\)', doc.read_text('utf8')):
            if url.startswith(('https:', 'http:', '#')):
                continue
            file = (doc.parent / url.split('#', 1)[0]).resolve()
            assert file.is_relative_to(folder) and file.is_file(), (doc, url)


def check_source(extracted: Path, interpreter: str):
    # Rebuild the course content in an isolated extracted source tree.
    paths = [extracted / 'content' / f for f in ('courses.json', 'narration.json')]
    initial = [p.read_bytes() for p in paths]
    env = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONPATH': '', 'STUDY_DEV': 'release-test'}
    subprocess.run([interpreter, '-m', 'curriculum.build'], cwd=extracted,
                   check=True, timeout=90, env=env)
    assert [p.read_bytes() for p in paths] == initial, '课程重建与发布不一致'
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([interpreter, 'scripts/dev.py'], cwd=extracted,
                            env={**env, 'STUDY_PORT': str(port)},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(160):
            assert proc.poll() is None, '源码服务启动失败'
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=6)
            try:
                conn.connect()
                break
            except OSError:
                conn.close()
                time.sleep(.1)
        else:
            raise RuntimeError('源码服务未响应')
        try:
            def fetch(url, headers=None):
                conn.request('GET', url, headers=headers or {})
                r = conn.getresponse()
                assert r.status == 200, (url, r.status)
                return r, r.read()
            ping = json.loads(fetch('/api/ping')[1])
            assert ping['service'] == 'qingtuan-study' and ping['needsSetup']
            assert fetch('/')[1] == (extracted / 'client/dist/index.html').read_bytes()
            info, text = fetch('/api/gate')
            assert json.loads(text)['local']
            cookie = {'cookie': info.getheader('set-cookie').partition(';')[0]}
            catalog = json.loads(fetch('/api/catalog', cookie)[1])
            assert len(catalog['books']) == 6 and len(catalog['lessons']) == 212
            assert catalog['version'] == ping['version']
            assert json.loads(fetch('/api/home', cookie)[1])['stats']['done'] == 0
            assert (extracted / '.work/release-test/study.sqlite3').is_file()
            print('源码独立启动、重建题库和空记录通过', ping['version'], flush=True)
        finally:
            conn.close()
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=15)


def verify(directory: Path, interpreter: str, write: bool):
    windows = directory / ARCHIVE
    source = directory / SOURCE
    with ZipFile(windows) as app, ZipFile(source) as src:
        binary = inspect_zip(app)
        code = inspect_zip(src, source=True)
        assert {'README.md', 'launcher.py', 'client/src/main.tsx', 'scripts/dev.py',
                'tests/release_check.py', 'requirements.txt', 'client/package-lock.json',
                'docs/逐课覆盖.csv', '家庭使用指南.html'} <= code
        assert NAME + '/青团学堂.exe' in binary
        with tempfile.TemporaryDirectory(prefix='重建 青团 ') as wd:
            tmp = Path(wd).resolve()
            src.extractall(tmp)
            check_links(tmp)
            installed = (directory / NAME).is_dir()
            if installed:
                check_links((directory / NAME).resolve())
            files = 0
            for item in binary:
                prefix = NAME + '/'
                path = item.removeprefix(prefix)
                counterpart = path.removeprefix('_internal/')
                if counterpart == '先读我.txt':
                    counterpart = 'tools/' + counterpart
                if counterpart in code:
                    assert app.read(item) == src.read(counterpart), item
                    files += 1
                elif path.startswith(('_internal/content/', '_internal/media/', '_internal/client/', 'docs/')):
                    raise AssertionError('源码缺少 ' + counterpart)
                if installed:
                    assert (directory / item).read_bytes() == app.read(item), item
            assert files > 3200
            print(len(binary), '个发行文件，', len(code), '个源码包文件，', files, '个共用文件一致，已解压核对', installed, flush=True)
            check_source(tmp, interpreter)

    manifest = ''
    for bundle in (windows, source):
        with bundle.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        manifest += digest + '  ' + bundle.name + '\n'
    sums = directory / 'SHA256SUMS.txt'
    if write:
        sums.write_text(manifest, encoding='utf-8', newline='\n')
    elif sums.is_file():
        assert sums.read_text('utf-8') == manifest
    print(manifest, end='')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--folder', type=Path, default=ROOT / 'release')
    p.add_argument('--python', type=Path, default=Path(sys.executable))
    p.add_argument('--write', action='store_true', help='校验通过后更新 SHA256SUMS.txt')
    args = p.parse_args()
    verify(args.folder.resolve(), str(args.python.resolve()), args.write)

