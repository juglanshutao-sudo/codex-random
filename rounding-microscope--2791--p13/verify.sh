#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 --version
python3 -B -m unittest -v
python3 -B verify.py
python3 -B budget_oracle.py
python3 -B run_lessons.py
