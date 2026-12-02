#!/bin/sh
set -eu
cd "$(dirname "$0")"
python tests/v0.py
node tests/model.cjs
python tests/reference.py
python tests/browser.py
