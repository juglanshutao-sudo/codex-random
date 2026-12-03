"""Exercise the registered command or serve the static entry in a disposable copy.

Install the per-project dependencies in the README files first. Emits JSON to
stdout. Place the script in its batch directory within the repository checkout.
"""
import concurrent.futures
import functools
import http.server
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import threading
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        args = dict(attrs)
        path = args.get('src') if tag == 'script' else args.get('href') if tag == 'link' else None
        if path and not urlsplit(path).scheme and not path.startswith('//'):
            self.paths.append(path)


def request_assets(folder):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            host = f'http://127.0.0.1:{server.server_port}/'
            assets = Assets()
            with urlopen(host, timeout=10) as response:
                assets.feed(response.read().decode())
            for path in assets.paths:
                with urlopen(urljoin(host, path), timeout=10) as response:
                    if response.status != 200 or not response.read(1):
                        raise ValueError(path)
            return {'http': 200, 'assets': assets.paths}
        finally:
            server.shutdown()
            thread.join()


def exercise(choice):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    with tempfile.TemporaryDirectory(prefix='lab-entry-') as scratch:
        folder = Path(scratch) / choice['path']
        shutil.copytree(HERE.parents[2] / choice['path'], folder)
        command = json.loads((folder / 'project.json').read_text())['run']
        if choice['slot'] in {'P09', 'P11'}:
            result = request_assets(folder)
        else:
            total = 0
            for part in command.split(' && '):
                process = subprocess.run(shlex.split(part), cwd=folder, env=env, capture_output=True,
                                         timeout=360, check=True)
                total += len(process.stdout)
            result = {'exit_code': 0, 'stdout_bytes': total}
        return dict(slot=choice['slot'], command=command, **result)


if __name__ == '__main__':
    choices = json.loads((HERE / 'candidates.json').read_text())['selected']
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(exercise, choices))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
