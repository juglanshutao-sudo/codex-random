#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest -v test_readmark
python3 probe.py | diff -u evidence/probe.json -
python3 checkpoint_modes.py | diff -u evidence/modes.json -
