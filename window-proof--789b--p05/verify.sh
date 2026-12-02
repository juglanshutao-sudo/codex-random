#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python proof0.py | diff - evidence/v0.json
bash run.sh verify
