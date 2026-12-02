#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python spike.py | diff - evidence/v0/spike.json
python verify.py | diff - evidence/v1/verification.json
python verify_revision.py | diff - evidence/v3/verification.json
sha256sum -c evidence/v3/source.sha256
echo "Verified model, holdout, path reconstruction, feedback and CSV."
