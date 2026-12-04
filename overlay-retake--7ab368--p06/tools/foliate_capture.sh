#!/usr/bin/env bash
# Run unprivileged in an isolated Linux test environment with a fresh desktop/profile.
set -euo pipefail
if [[ ${1:-} != --display ]]; then
  [[ $# == 3 ]] || { echo "usage: $0 book.epub NEW_RESULT_DIR pinned-controls.py" >&2; exit 2; }
  book=$(realpath "$1"); out=$(realpath -m "$2"); controls=$(realpath "$3")
  [[ ! -e $out && $EUID != 0 ]]
  printf '%s  %s\n' 5b686d37b5e62f46891e5655a62c3a0b734b965d87dd8796d17b864685353fc3 "$controls" | sha256sum --check --status
  mkdir -m 700 "$out"
  profile=$(mktemp -d)
  trap 'rm -rf -- "$profile"' EXIT
  export XDG_CONFIG_HOME="$profile/config" XDG_CACHE_HOME="$profile/cache" XDG_DATA_HOME="$profile/data" XDG_RUNTIME_DIR="$profile/run"
  mkdir -m 700 "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_RUNTIME_DIR"
  export GDK_BACKEND=x11 GTK_A11Y=atspi GSK_RENDERER=cairo LANG=C.UTF-8
  dbus-run-session -- xvfb-run -a -s '-screen 0 1366x900x24 -nolisten tcp' bash "$0" --display "$book" "$out" "$controls"
  exit
fi
book=$2; out=$3; controls=$4
cd "$out"
dpkg-query -W foliate libwebkitgtk-6.0-4 > versions.tsv
[[ $(dpkg-query -W -f='${Version}' foliate) == '4.~really3.1.1-1' ]]
sha256sum "$book" "$controls" > hashes.txt
cleanup() {
  if [[ -n ${rec:-} ]]; then kill -INT "$rec" 2>/dev/null || true; wait "$rec" || true; fi
  if [[ -n ${reader:-} ]]; then kill "$reader" 2>/dev/null || true; fi
  pulseaudio --kill 2>/dev/null || true
}
trap cleanup EXIT
pulseaudio --daemonize=yes --exit-idle-time=-1 -n \
  --load="module-native-protocol-unix socket=$XDG_RUNTIME_DIR/pulse.sock" --load="module-null-sink sink_name=retake"
export PULSE_SERVER="unix:$XDG_RUNTIME_DIR/pulse.sock" PULSE_SINK=retake
pactl list short sources > sources.tsv
grep -Fq retake.monitor sources.tsv
foliate "$book" >reader.out 2>reader.err & reader=$!
wid=
for _ in {1..100}; do
  kill -0 "$reader"
  wid=$(xdotool search --all --onlyvisible --pid "$reader" --name '^Harbour field notes$' || true)
  [[ $wid =~ ^[0-9]+$ ]] && break
  sleep 1
done
[[ $wid =~ ^[0-9]+$ ]] || { echo 'native book window unavailable' >&2; exit 3; }
xdotool windowmove "$wid" 0 0 windowsize "$wid" 1200 750 windowfocus --sync "$wid"
xdotool getwindowname "$wid" > window.txt
ffmpeg -nostdin -v error -f pulse -i retake.monitor -ac 1 -ar 48000 -c:a flac sink.flac > capture.log 2>&1 & rec=$!
sleep 1
kill -0 "$rec"
timeout 150 /usr/bin/python3 "$controls" "$reader" "$wid" "$out" > controls.log 2>&1
# Allow real-time playback and decoder changes on a slow desktop to finish.
sleep 45
kill -INT "$rec"; wait "$rec" || [[ $? == 255 ]]; unset rec
ffprobe -v error -show_streams -of json sink.flac > sink.json
