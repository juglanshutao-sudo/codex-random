"""Black-box audit of recovery publication against a controlled local HTTP server."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'demo/zenodo'
ORIGINAL = 'https://zenodo.org/oai2d'
NEXT = '2024-12-13T02:04:55Z'


class Replies(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.observed.append(self.path)
        code, body = self.server.reply
        self.send_response(code)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self,*args):
        pass


with HTTPServer(('127.0.0.1',0),Replies) as server, TemporaryDirectory() as scratch:
    server.observed=[]
    handler=Thread(target=server.serve_forever,daemon=True)
    handler.start()
    base=f'http://127.0.0.1:{server.server_port}/oai'
    folder=Path(scratch)
    journal=folder/'one-second.json'
    for name in ['identify.xml','one-second.xml','one-second.json']:
        (folder/name).write_text((SRC/name).read_text().replace(ORIGINAL,base))
    inputs={p:p.read_bytes() for p in folder.iterdir()}
    error=(ROOT/'reviews/zenodo-20241213-020455-020456-422.xml').read_text().replace(ORIGINAL,base)
    for label,status,xml,publish in [('422-html',422,'<html>upstream unavailable</html>',False),
                                      ('503-valid-xml',503,error,False),
                                      ('422-wrong-repo',422,error.replace(base,'https://other.example/oai'),False),
                                      ('422-valid',422,error,True)]:
        server.reply=status,xml.encode()
        output=folder/(label+'.zip')
        begin=len(server.observed)
        run=subprocess.run([sys.executable,'-B',str(ROOT/'recover.py'),str(journal),
                            '--next-until',NEXT,'--out',str(output)],capture_output=True,text=True)
        assert len(server.observed)==begin+1
        assert output.exists()==publish and run.returncode==(0 if publish else 2)
        assert all(path.read_bytes()==data for path,data in inputs.items())
        if publish:
            with ZipFile(output) as archive:
                t=json.loads(archive.read('transfer.json'))
                assert t['page']['http_status']==422 and t['state']=='empty' and t['checkpoint']['until']==NEXT
                assert hashlib.sha256(xml.encode()).hexdigest()==t['response_sha256']
        print(label,run.returncode,'published',output.exists(),'all input bytes preserved')
    server.shutdown()
    handler.join()
