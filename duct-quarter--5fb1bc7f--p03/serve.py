"""启动仅监听本机的实验界面。"""
import argparse
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from duct import DEFAULT, curve_csv, evaluate

class Handler(BaseHTTPRequestHandler):
    def send_data(self,code,mime,data):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path=='/':
            self.send_data(200,'text/html; charset=utf-8',Path(__file__).with_name('lab.html').read_bytes())
        elif self.path=='/default':
            self.send_data(200,'application/json',json.dumps(DEFAULT).encode())
        else:
            self.send_error(404)
    def do_POST(self):
        if self.path not in ('/evaluate','/csv'):
            self.send_error(404)
            return
        try:
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=8192:
                raise ValueError('输入大小超限')
            result=evaluate(json.loads(self.rfile.read(length)))
        except (ValueError,OverflowError,RecursionError) as e:
            self.send_data(400,'text/plain; charset=utf-8',str(e).encode())
            return
        if self.path=='/csv':
            buf=io.StringIO(newline='')
            curve_csv(result,buf)
            self.send_data(200,'text/csv',buf.getvalue().encode())
        else:
            self.send_data(200,'application/json',json.dumps(result,allow_nan=False).encode())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8043)
    port=parser.parse_args().port
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'http://127.0.0.1:{server.server_port}/',flush=True)
    server.serve_forever()
