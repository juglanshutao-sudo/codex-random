#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -v
python3 pulls.py list examples/harbor.xml --query proofs
python3 pulls.py pull examples/york-guide.xml air6
