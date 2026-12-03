#!/bin/sh
# Launch from any directory within the delivered repository. All test data is temporary.
set -eu
repo=$(git rev-parse --show-toplevel)
review="$repo/_lab/batches/20261202-ad336fbe1d/reviews/systems_review"
slot=${1:-}
case "$slot" in
    P13) frozen=3d407e701ae2f498acafad9039b693a1f42923bc; project=line-interval--ad33--p13 ;;
    P14) frozen=3d407e701ae2f498acafad9039b693a1f42923bc; project=portable-rows--ad33--p14 ;;
    P15) frozen=2ab76a99f55c2d6568f8d1decfec4bde7dd6ddba; project=merge-lookahead--ad33--p15 ;;
    P16) frozen=e8e5595e40d65d9eca2842bcbdb72a7d1a076204; project=make-seats--ad33--p16 ;;
    *) echo "Usage: sh replay-final.sh P13|P14|P15|P16" >&2; exit 2 ;;
esac
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
git -C "$repo" archive --format=tar --prefix="$project/" "$frozen:$project" > "$temp/project.tar"
tar -xf "$temp/project.tar" -C "$temp"
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
cd "$temp/$project"
case "$slot" in
    P13)
        make test verify demo demo-audit
        ;;
    P14)
        python3 -B -m unittest -v test_rowset.py
        python3 -B interop.py
        python3 -B exchange_runs.py
        python3 -B bench_algebra.py
        ;;
    P15)
        python3 -B -m unittest discover -s tests -p 'test*.py' -v
        python3 -OO -B -m unittest discover -s tests -p 'test*.py' -v
        python3 -B tests/oracle.py "$temp/bison"
        ;;
    P16)
        make --no-print-directory --jobserver-style=fifo -j2 -f v0/Makefile
        python3 -B tests/verify.py
        python3 -B tests/verify_pipe.py
        python3 -B tests/verify_nested.py
        ;;
esac
python3 -B "$review/$slot-check.py" "$temp/$project"
if [ "$slot" = P16 ]; then
    python3 -B "$review/P16-final-check.py" "$temp/$project" --require-pass
    python3 -B "$review/P16-final-make.py" "$temp/$project"
    python3 -B "$review/P16-final-stubborn.py" "$temp/$project"
    python3 -B "$review/P16-final-make-signal.py" "$temp/$project"
else
    python3 -B "$review/$slot-final-check.py" "$temp/$project"
fi
