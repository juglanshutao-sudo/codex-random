#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 -B checks/drop_probe.py
python3 -B checks/verify.py
python3 -B checks/handoff.py
sha256sum -c evidence/v3-source.sha256
