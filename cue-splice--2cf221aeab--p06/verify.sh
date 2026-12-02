#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B test_cues.py
python3 -B test_edl.py
