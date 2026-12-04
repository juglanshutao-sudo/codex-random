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
python3 -B "$qa/build-gap-ab.py" "$work/fixtures/partial.epub" "$work/split"
cp "$work/split/receipt.json" "$out/fixture-generation.json"
ffmpeg -version > "$out/ffmpeg-version.txt"
cp "$work/split/qa-only-separated-partial.epub" "$work/fixtures/separated.epub"
separated_sha=$(sha256sum "$work/fixtures/separated.epub" | cut -d" " -f1)
sudo -n true
ns="foliate-qa-$$"; qauser="foliateqa"
! id "$qauser" >/dev/null 2>&1
sudo useradd --no-create-home --user-group --shell /usr/sbin/nologin "$qauser"
stage=$(sudo mktemp -d /var/lib/foliate-gate.XXXXXX)
cleanup() { sudo ip netns del "$ns" >/dev/null 2>&1 || true; sudo rm -rf -- "$stage"; sudo userdel "$qauser" >/dev/null 2>&1 || true; rm -rf -- "$work"; }
trap cleanup EXIT
sudo chgrp "$qauser" "$stage"; sudo chmod 0750 "$stage"
sudo install -o root -g "$qauser" -m 0550 "$qa/probe.sh" "$stage/probe.sh"
sudo install -o root -g "$qauser" -m 0440 "$qa/controls.py" "$stage/controls.py"
for mode in partial separated; do
  sudo install -o root -g "$qauser" -m 0440 "$work/fixtures/$mode.epub" "$stage/$mode.epub"
done
sudo install -d -o "$qauser" -g "$qauser" -m 0700 "$stage/evidence"
sudo ip netns add "$ns"
sudo ip -n "$ns" link set lo up
expected=$(sudo ip netns exec "$ns" readlink /proc/self/ns/net)
[[ $expected != "$(readlink /proc/self/ns/net)" ]]
result=0
printf 'mode\texit\n' > "$out/results.tsv"
for mode in partial separated; do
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
      /usr/bin/bash "$1/probe.sh" "$3" "$1" "$4" "$1/evidence/$4" "$1/controls.py" "$5"
  ' gate "$stage" "$qauser" "$expected" "$mode" "$separated_sha" > "$out/$mode/launcher.log" 2>&1 || rc=$?
  for f in network.txt versions.tsv hashes.txt reader.out reader.err controls.utc.tsv window-title.txt renderer-security.json sinks.tsv sources.tsv capture.out capture.err capture-start.utc capture.ffprobe.json gate.status capture.mkv controls.log a11y-footer.json a11y-narration.json a11y-mo.json a11y-play.json a11y-after.json; do
    source="$stage/evidence/$mode/$f"
    # Stage regular files only, owned by the isolated uid; do not copy symlinks/hard links.
    sudo test -f "$source" && ! sudo test -L "$source" || continue
    [[ $(sudo stat -c '%U:%h:%s' -- "$source") =~ ^foliateqa:1:[0-9]+$ ]] || exit 5
    [[ $(sudo stat -c '%s' -- "$source") -le 75000000 ]] || exit 5
    sudo -u "$qauser" cat -- "$source" > "$out/$mode/$f"
  done
  printf '%s\t%s\n' "$mode" "$rc" >> "$out/results.tsv"
  [[ $rc == 0 ]] || result=1
done
exit "$result"
