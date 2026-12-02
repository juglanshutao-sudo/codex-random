#!/bin/sh
# Compare before/after snapshots, then commit against the previewed event.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
game="$tmp/desk.json"
run() {
    action=$1
    shift
    python3 ledger.py "$action" "$game" "$@"
}
reject() {
    if run "$@" 2>&1; then
        exit 1
    else
        code=$?
        test "$code" -eq 2
        echo "退出码 $code"
    fi
}
run new
run roll X X X X X X X X X X X X
cp "$game" "$tmp/before"
run preview 9 8/
reject preview 9 99
cmp "$game" "$tmp/before"
echo "合法预演与非法预演后，文件字节均与原始存档一致。"
run fix 9 8/ --if-event 1
cp "$game" "$tmp/committed"
reject fix 9 7/ --if-event 1
reject show --at 3
cmp "$game" "$tmp/committed"
echo "旧序号提交与越界读取均未更改存档。"
run history
run show --at 1
run show --at 2
run preview 10 X-
