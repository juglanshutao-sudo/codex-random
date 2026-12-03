"""Python convenience launcher. Browser mode has no dependencies."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("point", "sweep"):
        node = shutil.which("node")
        if not node:
            sys.exit("请安装 Node.js 18 或以上，或直接用浏览器打开 index.html。")
        sys.exit(subprocess.call([node, str(ROOT / "cli.js"), *sys.argv[1:]]))
    p = argparse.ArgumentParser(description="复步导数实验。另有 point/sweep 子命令。")
    p.add_argument("cmd", choices=["serve"])
    p.add_argument("--port", type=int, default=8762)
    a = p.parse_args()
    if not 1 <= a.port <= 65535:
        p.error("端口必须为 1 至 65535。")
    try:
        with ThreadingHTTPServer(("127.0.0.1",a.port), partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server:
            print(f"http://127.0.0.1:{a.port}/", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        p.exit(2, str(exc) + "\n")

if __name__=="__main__":
    main()
