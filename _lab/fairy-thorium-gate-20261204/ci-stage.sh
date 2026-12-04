#!/usr/bin/env bash
set -euo pipefail
umask 077
qa=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$1; out=$2
pin=2cb25abb990d5c673b575d37a2c48078cc350a00
project=overlay-retake--7ab368--p06
tree=c787bae74e28754471ca2575081667a9df52f38b
mkdir -p "$out"
[[ "$(git -C "$repo" rev-parse HEAD)" == "$pin" ]]
[[ "$(git -C "$repo" rev-parse "$pin:$project")" == "$tree" ]]
printf '%s\t%s\t%s\n' "$pin" "$tree" "$project" > "$out/subject.tsv"
work=$(mktemp -d)
python3 -B "$qa/prepare_inputs.py" "$repo/$project" "$work/fixtures"
asset=$work/Thorium.AppImage
curl --proto '=https' --proto-redir '=https' --fail --location --retry 2 --max-time 120 \
  -o "$asset" https://github.com/edrlab/thorium-reader/releases/download/v3.5.1/Thorium-3.5.1-x86_64.AppImage
[[ $(stat -c '%s' "$asset") == 141407999 ]]
printf '%s  %s\n' 906675d518197a4e88eff1d349818db21e49c7979806c325b52e30e31dd22312 "$asset" | sha256sum -c - > "$out/upstream-asset.txt"
sudo -n true
ns="thorium-qa-$$"; qauser="thoriumqa"
! id "$qauser" >/dev/null 2>&1
sudo useradd --no-create-home --user-group --shell /usr/sbin/nologin "$qauser"
stage=$(sudo mktemp -d /var/tmp/thorium-gate.XXXXXX)
cleanup() { sudo ip netns del "$ns" >/dev/null 2>&1 || true; sudo rm -rf -- "$stage"; sudo userdel "$qauser" >/dev/null 2>&1 || true; rm -rf -- "$work"; }
trap cleanup EXIT
sudo chgrp "$qauser" "$stage"; sudo chmod 0750 "$stage"
sudo install -o root -g "$qauser" -m 0550 "$qa/gh-probe.sh" "$stage/probe.sh"
sudo install -o root -g "$qauser" -m 0550 "$asset" "$stage/Thorium.AppImage"
for mode in complete partial; do
  sudo install -o root -g "$qauser" -m 0440 "$work/fixtures/$mode.epub" "$stage/$mode.epub"
done
sudo install -d -o "$qauser" -g "$qauser" -m 0700 "$stage/evidence"
sudo ip netns add "$ns"
sudo ip -n "$ns" link set lo up
expected=$(sudo ip netns exec "$ns" readlink /proc/self/ns/net)
[[ $expected != "$(readlink /proc/self/ns/net)" ]]
result=0
printf 'mode\texit\n' > "$out/results.tsv"
for mode in complete partial; do
  mkdir "$out/$mode"
  rc=0
  sudo ip netns exec "$ns" unshare --mount --propagation private /bin/bash -ceu '
    mount -t tmpfs -o mode=0755,nosuid,nodev tmpfs /run
    mount -t tmpfs -o mode=1777,nosuid,nodev tmpfs /tmp
    mount -t tmpfs -o mode=1777,nosuid,nodev tmpfs /dev/shm
    cd "$1"
    ulimit -c 0
    exec setpriv --reuid "$2" --regid "$2" --clear-groups --reset-env \
      env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC \
      timeout --signal=TERM --kill-after=10 125 \
      /usr/bin/bash "$1/probe.sh" "$3" "$1/Thorium.AppImage" "$1" "$4" "$1/evidence/$4"
  ' gate "$stage" "$qauser" "$expected" "$mode" > "$out/$mode/launcher.log" 2>&1 || rc=$?
  for f in network.txt hashes.txt image.log reader.out reader.err controls.utc.tsv window-title.txt process-argv.json sinks.tsv sources.tsv capture.out capture.err capture.ffprobe.json gate.status capture.mkv; do
    source="$stage/evidence/$mode/$f"
    # Stage regular files only, owned by the isolated uid; do not copy symlinks/hard links.
    sudo test -f "$source" && ! sudo test -L "$source" || continue
    [[ $(sudo stat -c '%U:%h:%s' -- "$source") =~ ^thoriumqa:1:[0-9]+$ ]] || exit 5
    [[ $(sudo stat -c '%s' -- "$source") -le 75000000 ]] || exit 5
    sudo -u "$qauser" cat -- "$source" > "$out/$mode/$f"
  done
  printf '%s\t%s\n' "$mode" "$rc" >> "$out/results.tsv"
  [[ $rc == 0 ]] || result=1
done
exit "$result"
