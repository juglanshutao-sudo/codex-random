#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c evidence/v0-source.sha256
sha256sum -c evidence/v1-source.sha256
python3 checks/v0.py | diff - evidence/v0-trace.txt
python3 checks/validate.py
python3 check_volume.py examples/oriented-basis.json evidence/oriented-basis.cert.json
python3 check_volume.py examples/grid-4x4.json evidence/grid-4x4.cert.json
