#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c evidence/v0-source.sha256
sha256sum -c evidence/v3-source.sha256
python3 checks/v0.py | diff - evidence/v0-trace.txt
python3 checks/bound_recheck.py | diff - evidence/v2-recheck.txt
python3 checks/validate.py
python3 checks/check_content.py
python3 check_volume.py examples/oriented-basis.json evidence/oriented-basis.cert.json
python3 check_volume.py examples/oriented-basis.json evidence/oriented-basis-v3.cert.json
python3 check_volume.py examples/grid-4x4.json evidence/grid-4x4.cert.json
