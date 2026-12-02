"""Local print studio. POST accepts an image, returns imposition files in-memory."""
import argparse
import base64
import binascii
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import json
from pathlib import Path
from PIL import Image
from poster import make_map, make_tiles, plan, read_image

ROOT=Path(__file__).resolve().parent
MAX_REQUEST=16*1024*1024

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,kind,body):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path=="/":
            return self.reply(200,"text/html; charset=utf-8",(ROOT/"studio.html").read_bytes())
        self.send_error(404)

    def do_POST(self):
        if self.path!="/compose" or self.headers.get_content_type()!="application/json":
            return self.send_error(415)
        try:
            size=int(self.headers.get("Content-Length","-1"))
            if not 0<size<=MAX_REQUEST:
                raise ValueError("Choose an image below 11 MB.")
            request=json.loads(self.rfile.read(size))
            image=request.get("image")
            source=BytesIO(base64.b64decode(image,validate=True)) if image else ROOT/"examples/wave-field.png"
            img=read_image(source)
            doc=plan(img.size,**request["settings"])
            pdf=make_tiles(img,doc)
            overview=make_map(img,doc)
            img.thumbnail((1400,1000))
            preview=BytesIO()
            img.save(preview,format="JPEG",quality=89)
            enc=lambda b:base64.b64encode(b).decode()
            response=dict(plan=doc,preview=enc(preview.getvalue()),tiles=enc(pdf),assembly=enc(overview))
            self.reply(200,"application/json",json.dumps(response).encode())
        except (ValueError,TypeError,KeyError,OSError,binascii.Error,Image.DecompressionBombError) as e:
            self.reply(400,"text/plain; charset=utf-8",str(e).encode())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Run the offline poster print studio.")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    with HTTPServer(("127.0.0.1",args.port),Handler) as server:
        print(f"Open http://127.0.0.1:{server.server_port}",flush=True)
        server.serve_forever()
