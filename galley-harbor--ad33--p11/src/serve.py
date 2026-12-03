"""Localhost player server with byte-range support for immediate WAV seeks."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re


class PlayerFiles(SimpleHTTPRequestHandler):
    def send_head(self):
        requested=self.headers.get("Range","")
        path=Path(self.translate_path(self.path))
        self.byte_count=None
        if not requested or not path.is_file():
            return super().send_head()
        size=path.stat().st_size
        match=re.fullmatch(r"bytes=(\d*)-(\d*)",requested)
        if not match or not any(match.groups()):
            self.send_error(416,"Invalid byte range")
            return
        first,last=match.groups()
        if not first:
            begin=max(0,size-int(last));end=size-1
        else:
            begin=int(first);end=min(int(last),size-1) if last else size-1
        if begin>=size or end<begin:
            self.send_response(416);self.send_header("Content-Range",f"bytes */{size}")
            self.end_headers();return
        file=path.open("rb")
        file.seek(begin);self.byte_count=end-begin+1
        self.send_response(206)
        self.send_header("Content-Type",self.guess_type(str(path)))
        self.send_header("Accept-Ranges","bytes")
        self.send_header("Content-Range",f"bytes {begin}-{end}/{size}")
        self.send_header("Content-Length",str(self.byte_count))
        self.end_headers()
        return file

    def copyfile(self,source,output):
        try:
            if self.byte_count is None:
                return super().copyfile(source,output)
            left=self.byte_count
            while left:
                data=source.read(min(65536,left))
                if not data:break
                output.write(data);left-=len(data)
        except (ConnectionResetError,BrokenPipeError):
            # Media elements close metadata probes when they have enough header bytes.
            return


def create_server(root,port=0):
    return ThreadingHTTPServer(("127.0.0.1",port),partial(PlayerFiles,directory=root))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--port",type=int,default=0)
    a=p.parse_args()
    with create_server(a.root,a.port) as server:
        print(f"http://127.0.0.1:{server.server_port}/index.html",flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
