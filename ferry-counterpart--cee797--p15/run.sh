#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python src/probe.py
python src/build.py
python src/blind_proof.py --reverse --seed "$(cat evidence/proof-seed.txt)"
python src/check_workshop.py edition/print-kit.pdf evidence/v3-workshop-text.json
python src/verify.py
python src/check_light.py
