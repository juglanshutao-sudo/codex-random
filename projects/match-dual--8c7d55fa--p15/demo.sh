#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
for name in lab-shift outage ortools-reference; do
    echo "$ python3 -B solve.py examples/$name.json | python3 -B verify.py --explain examples/$name.json -"
    python3 -B solve.py "examples/$name.json" | python3 -B verify.py --explain "examples/$name.json" -
done
expect_rejection() {
    echo "$ $*"
    if "$@"; then
        echo "预期拒绝，实际成功" >&2
        return 1
    else
        local status=$?
        echo "exit=$status"
        test "$status" -eq 2
    fi
}
expect_rejection python3 -B solve.py examples/invalid-ragged.json
expect_rejection python3 -B verify.py examples/lab-shift.json examples/tampered.proof.json
