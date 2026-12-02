#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum --check evidence/source.sha256
python evidence/v0.py >/dev/null
python evidence/check.py
