#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
case "${1:-}" in ''|--browser) ;; *) echo 'Usage: bash verify.sh [--browser]' >&2; exit 2;; esac
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
sha256sum -c evidence/source.sha256
sha256sum -c evidence/browser.sha256
node --check app.js
node tools/probe.cjs > "$scratch/v0.json"
cmp evidence/v0.json "$scratch/v0.json"
node tools/check.cjs
# Detect a missing host capability before starting Chromium. It uses Unix IPC
# even when every HTTP request is fulfilled with local files.
if ! python - >"$scratch/ipc" 2>&1 <<'PYIPC'
import socket
try:
    a,b=socket.socketpair()
    a.shutdown(socket.SHUT_WR)
except OSError as exc:
    print(f"Unix IPC: {exc}")
    raise SystemExit(1)
PYIPC
then
  cat "$scratch/ipc" >&2
  echo '浏览器本次未运行。Chromium 需要本机 Unix 套接字及 shutdown 权限；纯规则、棋谱及归档证据已核验。' >&2
  if test "${1:-}" = --browser; then exit 1; fi
  exit 0
fi
python tools/play.py "$scratch" > "$scratch/run.json"
cmp evidence/campaign.json "$scratch/campaign.json"
cat "$scratch/run.json"
