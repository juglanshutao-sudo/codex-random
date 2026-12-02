#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 probe.py | cmp - evidence/v0-probe.json
python3 verify.py
python3 verify_context.py
