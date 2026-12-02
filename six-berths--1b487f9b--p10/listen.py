"""Local record player. WAV byte ranges permit instant chapter jumps."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


class AlbumHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        self.remaining = None
        path = Path(self.translate_path(self.path))
        if path.suffix.lower() != ".wav" or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        start, end, status = 0, size-1, 200
        header = self.headers.get("Range")
        if header:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
            if match and any(match.groups()):
                lo, hi = match.groups()
                start = int(lo) if lo else max(0, size-int(hi))
                end = min(end,int(hi)) if lo and hi else end
            else:
                start = size
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range",f"bytes */{size}")
                self.end_headers()
                return None
            status = 206
        self.remaining = end-start+1
        self.send_response(status)
        self.send_header("Content-Type","audio/wav")
        self.send_header("Content-Length",str(self.remaining))
        self.send_header("Accept-Ranges","bytes")
        if status==206:
            self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
        self.end_headers()
        f=path.open("rb")
        f.seek(start)
        return f

    def copyfile(self, source, outputfile):
        if self.remaining is None:
            return super().copyfile(source, outputfile)
        try:
            while self.remaining:
                chunk=source.read(min(self.remaining,65536))
                if not chunk: break
                outputfile.write(chunk)
                self.remaining-=len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass


if __name__ == "__main__":
    print("http://127.0.0.1:3210",flush=True)
    ThreadingHTTPServer(("127.0.0.1",3210),partial(AlbumHandler,directory=ROOT)).serve_forever()
