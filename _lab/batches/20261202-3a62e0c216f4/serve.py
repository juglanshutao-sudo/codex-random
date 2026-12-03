"""Serve this batch's exhibition and products. Run with Python 3.10+."""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


class ExhibitionHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if urlsplit(self.path).path == "/":
            self.send_response(302)
            self.send_header("Location", f"/_lab/batches/{HERE.name}/index.html")
            self.end_headers()
            return None
        path = Path(self.translate_path(self.path))
        if path.suffix.lower() == ".md" and path.is_file() and shutil.which("pandoc"):
            # Relative document links keep their original directory as the URL base.
            result = subprocess.run(
                ["pandoc", "--from=gfm", "--to=html5", "--standalone",
                 "--metadata", "title=" + path.stem, str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if result.returncode == 0:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(result.stdout)))
                self.end_headers()
                return BytesIO(result.stdout)
        return super().send_head()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3100)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="batch-exhibition-") as temp:
        web = Path(temp)
        for directory in ROOT.glob("*--3a62--p??"):
            (web / directory.name).symlink_to(directory, target_is_directory=True)
        batch_link = web / "_lab" / "batches" / HERE.name
        batch_link.parent.mkdir(parents=True)
        batch_link.symlink_to(HERE, target_is_directory=True)
        handler = functools.partial(ExhibitionHandler, directory=str(web))
        with ThreadingHTTPServer((args.bind, args.port), handler) as server:
            print(f"Serving the batch exhibition on {args.bind}, port {server.server_port}", flush=True)
            server.serve_forever()


if __name__ == "__main__":
    main()
