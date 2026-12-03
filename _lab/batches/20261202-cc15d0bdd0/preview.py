"""Serve the local exhibit, published evidence and the word game's native HTTP flow."""
import argparse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GAME = 'ghost-deposition--cc15d0bdd0--p09'
sys.path.insert(0, str(ROOT / GAME))
from play import Server as GameHandler
from reading import markdown, review_directory

EXHIBIT = '/' + (HERE / 'exhibit.html').relative_to(ROOT).as_posix()
PROJECTS = tuple(p.resolve() for p in ROOT.glob('*--cc15d0bdd0--p??') if p.is_dir())
BATCH_FILES = PROJECTS + (HERE,)


class ExhibitHandler(SimpleHTTPRequestHandler, GameHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      '.md': 'text/plain; charset=utf-8', '.csv': 'text/plain; charset=utf-8',
                      '.txt': 'text/plain; charset=utf-8', '.json': 'application/json; charset=utf-8',
                      '.py': 'text/plain; charset=utf-8', '.lus': 'text/plain; charset=utf-8'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def local_file_allowed(self):
        urlpath = unquote(urlsplit(self.path).path)
        path = (ROOT / urlpath.lstrip('/')).resolve()
        return any(path == top or top in path.parents for top in BATCH_FILES)

    def redirect(self, target):
        self.send_response(302)
        self.send_header('Location', target)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        if self.path == '/exhibit-runtime.json':
            return self.reply({'game': '/table/'})
        if self.path == '/':
            return self.redirect(EXHIBIT)
        if self.path in ('/table/', '/table'):
            self.path = '/'
            return GameHandler.do_GET(self)
        if self.path.startswith('/') and '/' not in self.path[1:] and not self.local_file_allowed():
            return GameHandler.do_GET(self)
        if self.local_file_allowed():
            url = urlsplit(self.path)
            file = (ROOT / unquote(url.path).lstrip('/')).resolve()
            if file.is_dir() and url.query == 'files=1':
                listing = self.list_directory(str(file))
                if listing is not None:
                    with listing:
                        self.copyfile(listing, self.wfile)
                return
            if file.is_file() and file.suffix.lower() == '.md' and url.query != 'raw=1':
                return self.send(markdown(file, EXHIBIT), 'text/html; charset=utf-8')
            if file.is_dir() and file.parent == HERE / 'reviews' and url.path.endswith('/'):
                return self.send(review_directory(file, EXHIBIT), 'text/html; charset=utf-8')
            return SimpleHTTPRequestHandler.do_GET(self)
        self.send_error(404)

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            # The browser can cancel an image or audio request on navigation.
            self.close_connection = True

    def do_HEAD(self):
        if self.local_file_allowed():
            return SimpleHTTPRequestHandler.do_HEAD(self)
        self.send_error(404)

    def do_POST(self):
        return GameHandler.do_POST(self)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=3000)
    options = parser.parse_args()
    with HTTPServer(('127.0.0.1', options.port), ExhibitHandler) as server:
        print(f'Exhibit http://127.0.0.1:{server.server_port}/', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
