#!/usr/bin/env bash
set -euo pipefail
umask 077
qa=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$1; out=$2
pin=0deb966e8d096ba48030851aedbf20ed51ca870e
project=overlay-retake--7ab368--p06
tree=350f020b712ce1a3b11b0ab376ec3f9f8c45cb03
mkdir -p "$out"
[[ "$(git -C "$repo" rev-parse HEAD)" == "$pin" ]]
[[ "$(git -C "$repo" rev-parse "$pin:$project")" == "$tree" ]]
printf '%s\t%s\t%s\n' "$pin" "$tree" "$project" > "$out/subject.tsv"
work=$(mktemp -d)
mkdir "$work/fixtures"
install -m 0444 "$repo/$project/evidence/v1-demo/draft.epub" "$work/fixtures/partial.epub"
install -m 0444 "$repo/$project/evidence/fdeep-r1/partial.epub" "$work/fixtures/separated.epub"
install -m 0444 "$repo/$project/evidence/fdeep-r1/full.epub" "$work/fixtures/full.epub"
(
  cd "$work/fixtures"
  sha256sum -c <<'EOF'
3257c045d59915fafd67734667e8450ddd3d81a12faa161aa0fb6722328172dc  partial.epub
b2cb878cdefe1e6f83786de59838c661dd7b3af41dc74f7dc189290a925107c5  separated.epub
663383c9557cd611efdaef4ccccb58bcf2f20376de426cc0d6e9caafd4896f73  full.epub
EOF
) > "$out/epub-sha-check.txt"
separated_sha=b2cb878cdefe1e6f83786de59838c661dd7b3af41dc74f7dc189290a925107c5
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
for mode in partial separated full; do
  sudo install -o root -g "$qauser" -m 0440 "$work/fixtures/$mode.epub" "$stage/$mode.epub"
done
sudo install -d -o "$qauser" -g "$qauser" -m 0700 "$stage/evidence"
sudo ip netns add "$ns"
sudo ip -n "$ns" link set lo up
expected=$(sudo ip netns exec "$ns" readlink /proc/self/ns/net)
[[ $expected != "$(readlink /proc/self/ns/net)" ]]
result=0
printf 'mode\texit\n' > "$out/results.tsv"
for mode in partial separated full; do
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
