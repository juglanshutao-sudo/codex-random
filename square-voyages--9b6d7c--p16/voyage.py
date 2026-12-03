#!/usr/bin/env python3
"""Read an exact flight from a JSON file, stdin, or launch the local exhibit."""
import argparse
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from src.voyages import solve, Invalid

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description='方格航线 · 精确首返及顶点证书')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('input', nargs='?', help='输入 JSON 文件，或 - 表示标准输入')
    group.add_argument('--serve', type=int, metavar='PORT', help='在本机端口启动浏览器体验')
    args = parser.parse_args()
    if args.serve is not None:
        server = ThreadingHTTPServer(('127.0.0.1', args.serve), partial(Handler, directory=ROOT/'static'))
        print(f'方格航线  http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return
    try:
        raw = sys.stdin.read(32769) if args.input == '-' else Path(args.input).read_text(encoding='utf-8')
        print(json.dumps(calculate(raw), ensure_ascii=False, indent=2))
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f'输入错误：{err}\n')


def calculate(raw):
    if len(raw) > 32768:
        raise Invalid('输入大于 32 KiB。')
    return solve(json.loads(raw))


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/flight':
            self.send_error(404)
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 32768:
                raise Invalid('请求长度必须在 1 至 32768 字节之间。')
            body = calculate(self.rfile.read(size).decode('utf-8'))
            status = 200
        except (ValueError, RecursionError) as err:
            body, status = {'error': str(err)}, 400
        payload = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == '__main__':
    main()
