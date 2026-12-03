"""Replay the selected batch projects on a clean Linux checkout."""
import base64
import contextlib
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import threading

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

@contextlib.contextmanager
def serve(folder, port):
    if port is None:
        yield
        return
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield
        finally:
            server.shutdown()
            thread.join()

def evidence(folder, filename):
    """Emit only explicitly listed files newly produced by the named project."""
    path = (folder / filename).resolve()
    if folder not in path.parents or not path.is_file():
        raise ValueError(f"Missing evidence {path}")
    data = path.read_bytes()
    if len(data) > 1400000:
        raise ValueError(f"Evidence too large: {filename} ({len(data)} bytes)")
    encoded = base64.b64encode(data).decode("ascii")
    digest = hashlib.sha256(data).hexdigest()
    print("BATCH_EVIDENCE", folder.name, filename, len(data), digest, flush=True)
    for offset in range(0, len(encoded), 6000):
        print("BATCH_BYTES", folder.name, filename, offset, encoded[offset:offset+6000], flush=True)

def main():
    print(platform.platform(), flush=True)
    failures = []
    env = os.environ.copy()
    env["CHROME_BIN"] = shutil.which("google-chrome") or shutil.which("chromium") or ""
    env["CHROME_PATH"] = env["CHROME_BIN"]
    tasklist = json.loads((HERE / "checks.json").read_text())
    for task in tasklist["tasks"]:
        folder = (ROOT / task["directory"]).resolve()
        if folder.parent != ROOT or "--aab35e--p" not in folder.name:
            raise ValueError(f"Invalid project directory {folder}")
        with serve(folder, task.get("port")):
            for command in task["commands"]:
                print(f"BEGIN_CHECK {folder.name} {command}", flush=True)
                result = subprocess.run(command, cwd=folder, env=env, check=False)
                print(f"END_CHECK {folder.name} {result.returncode}", flush=True)
                if result.returncode:
                    failures.append([folder.name, command, result.returncode])
            for filename in task.get("capture", []):
                try:
                    evidence(folder, filename)
                except (ValueError, OSError) as error:
                    failures.append([folder.name, str(error)])
    if failures:
        raise SystemExit(f"Failed commands or missing evidence: {failures}")

if __name__ == "__main__":
    main()
