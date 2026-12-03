"""Run UI checks on an ephemeral loopback port, without a standing HTTP service."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('script',choices=['turn_clock','preview','browser'])
p.add_argument('--entry',default='index.html',choices=['index.html','demo.html'])
p.add_argument('--evidence',type=Path)
args=p.parse_args()
with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root))) as server:
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    command=[sys.executable,'-B',str(root/'tests'/(args.script+'.py'))]
    url='http://127.0.0.1:'+str(server.server_port)+'/'+args.entry
    if args.script=='browser':
        command.extend(['--url',url])
        if args.evidence:command.extend(['--evidence',str(args.evidence)])
    else:
        command.append(url)
        if args.evidence:command.append(str(args.evidence))
    try:
        subprocess.run(command,check=True)
    finally:
        server.shutdown()
