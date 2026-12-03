#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
for example in ring pipeline exclusive producer
do
    printf '\n%s\n' "$example"
    python3 omega.py "examples/$example.json" --export "$stage/tree.json"
    python3 check.py "examples/$example.json" "$stage/tree.json"
done
printf '\n%s\n' 'node budget = 2'
python3 omega.py examples/pipeline.json --nodes 2 --export "$stage/tree.json"
python3 check.py examples/pipeline.json "$stage/tree.json"
printf '\n%s\n' 'unsupported reset arc'
if python3 omega.py examples/invalid-reset.json; then
    echo 'unexpected acceptance' >&2
    exit 1
else
    code=$?
    [ "$code" = 2 ] || exit "$code"
    echo 'diagnosed, exit 2'
fi

printf '\n%s\n' 'reopen a one-node proof for six new targets without fresh sampling'
python3 omega.py examples/send.json --nodes 1 --witness-states 2 --export "$stage/partial.json"
python3 omega.py examples/send.json --reuse "$stage/partial.json" --targets examples/send-new-targets.json --witness-states 0 --export "$stage/requeried.json"
python3 check.py examples/send.json "$stage/requeried.json" --targets examples/send-new-targets.json
