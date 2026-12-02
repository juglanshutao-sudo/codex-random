#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 --version
python3 -m unittest discover -s tests -v
for file in examples/*.lin; do
    echo "\$ python3 lineage.py $file"
    status=0
    python3 lineage.py "$file" || status=$?
    echo "exit $status"
    case "$file" in
        *-error.lin|*infinite.lin) test "$status" = 1 ;;
        *) test "$status" = 0 ;;
    esac
done
