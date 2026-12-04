#!/usr/bin/env bash
# Detached runtime only; see GITHUB_GATE.md. No signing, upload, or action orchestration.
set -euo pipefail
if [[ ${1-} == --inside-x ]]; then
  shift
  app=$1; epub=$2; output=$3
  cd "$output"
  trap 'if [[ -n ${recorder-} ]]; then kill -INT "$recorder" 2>/dev/null || true; wait "$recorder" || true; fi; if [[ -n ${reader-} ]]; then kill "$reader" 2>/dev/null || true; wait "$reader" || true; fi; pulseaudio --kill >/dev/null 2>&1 || true' EXIT
  pulseaudio --daemonize=yes --exit-idle-time=-1 -n \
    --load="module-native-protocol-unix socket=$XDG_RUNTIME_DIR/pulse.sock auth-anonymous=0" \
    --load="module-null-sink sink_name=qa_sink"
  export PULSE_SERVER="unix:$XDG_RUNTIME_DIR/pulse.sock" PULSE_SINK=qa_sink
  pactl list short sinks > sinks.tsv
  pactl list short sources > sources.tsv
  grep -F 'qa_sink.monitor' sources.tsv >/dev/null
  "$app" "$epub" >reader.out 2>reader.err &
  reader=$!
  stamp() { printf '%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)" "$*" >> controls.utc.tsv; }
  stamp native-launch "$reader" "$epub"
  # Target only the visible title on the private X server, never a user window.
  declare -a windows=()
  for (( i=0; i<75; i++ )); do
    kill -0 "$reader" 2>/dev/null || { stamp BLOCKED-native-process-exited; exit 4; }
    mapfile -t windows < <(xdotool search --onlyvisible --name 'Harbour field notes' || true)
    if (( ${#windows[@]} == 1 )); then break; fi
    sleep 1
  done
  (( ${#windows[@]} == 1 )) || { stamp BLOCKED-reader-window-not-unambiguous; exit 4; }
  wid=${windows[0]}
  xdotool getwindowname "$wid" > window-title.txt
  xdotool windowfocus --sync "$wid"
  stamp selected-reader-window "$wid"
  # A launcher adding broad sandbox-disable flags also fails this gate.
  python3 - "$reader" > process-argv.json <<'PYCLI'
import json,os,pathlib,sys
root=int(sys.argv[1]); tree={root}; links={}
for p in pathlib.Path("/proc").iterdir():
 if not p.name.isdecimal(): continue
 try:
  lines=(p/"status").read_text().splitlines()
  parent=int(next(x.split()[1] for x in lines if x.startswith("PPid:")))
  links[int(p.name)]=parent
 except (OSError,StopIteration,ValueError): continue
while True:
 new=tree | {i for i,j in links.items() if j in tree}
 if new==tree:break
 tree=new
opts=[]
for i in sorted(tree):
 try: a=(pathlib.Path("/proc")/str(i)/"cmdline").read_bytes().decode(errors="replace").split("\0")
 except OSError: continue
 # Retain only argv of the app's descendants in the dedicated uid / user session.
 opts.append({"pid":i,"argv":a})
print(json.dumps(opts,indent=2))
if not opts or not any(x["pid"]==root and x["argv"][0] for x in opts):raise SystemExit(4)
bad={"--no-sandbox","--disable-seccomp-filter-sandbox","--disable-namespace-sandbox","--disable-setuid-sandbox"}
if any(any(a.split("=",1)[0] in bad for a in x["argv"]) for x in opts): raise SystemExit(4)
PYCLI
  ffmpeg -hide_banner -loglevel warning -y -thread_queue_size 1024 \
    -f x11grab -framerate 24 -video_size 1366x900 -i "${DISPLAY}.0" \
    -thread_queue_size 1024 -f pulse -i qa_sink.monitor -c:v libx264 -preset ultrafast -crf 18 -c:a flac \
    capture.mkv >capture.out 2>capture.err &
  recorder=$!
  stamp capture-launched "$recorder"
  for (( i=0; i<10; i++ )); do
    kill -0 "$recorder" 2>/dev/null || { stamp BLOCKED-monitor-or-capture; exit 4; }
    [[ ! -s capture.mkv ]] || break
    sleep 1
  done
  [[ -s capture.mkv ]] || { stamp BLOCKED-empty-capture; exit 4; }
  key() {
    [[ $(xdotool getwindowfocus) == "$wid" ]] || { stamp BLOCKED-native-focus-lost; exit 4; }
    stamp key "$1"
    xdotool key --clearmodifiers "$1"
  }
  key ctrl+2; sleep 5.2
  key ctrl+2; sleep 0.6
  key ctrl+3; sleep 1.4
  key ctrl+1; sleep 1.4
  key ctrl+shift+Right; sleep 1.0
  key ctrl+2; sleep 4.2
  stamp capture-stop
  kill -INT "$recorder"; wait "$recorder" || true
  unset recorder
  ffprobe -v error -show_format -show_streams -of json capture.mkv > capture.ffprobe.json
  grep -F '"codec_type": "audio"' capture.ffprobe.json >/dev/null
  grep -F '"codec_type": "video"' capture.ffprobe.json >/dev/null
  printf '%s\n' 'CAPTURE_READY_NOT_PLAYBACK_CERTIFIED' > gate.status
  exit 0
fi
(( EUID != 0 && $# == 5 )) || { echo 'usage: gh-probe.sh expected-netns AppImage fixture-dir complete|partial evidence-dir' >&2; exit 2; }
expected_ns=$1; appimage=$(realpath "$2"); fixtures=$(realpath "$3"); mode=$4; output=$(realpath -m "$5")
[[ $(uname -m) == x86_64 && $(readlink /proc/self/ns/net) == "$expected_ns" ]] || { echo BLOCKED_wrong_arch_or_net_namespace >&2; exit 4; }
for exe in ip Xvfb xvfb-run xauth dbus-run-session ffmpeg ffprobe xdotool pulseaudio pactl sha256sum; do command -v "$exe" >/dev/null || { echo "BLOCKED_missing_$exe" >&2; exit 4; }; done
[[ ! -e $output ]]
mkdir "$output"
{ ip -o link show; ip -o -4 route show table all; ip -o -6 route show table all; } > "$output/network.txt"
# No veth, default, non-loopback route or interface may exist.
[[ $(ip -o link show | awk -F': ' '{print $2}') == lo ]]
[[ -z $(ip -4 route show table all default) && -z $(ip -6 route show table all default) ]]
awk '$1=="default" {exit 1} {for(i=1;i<NF;i++) if($i=="dev" && $(i+1)!="lo") exit 1}' "$output/network.txt"
ip -o link show up dev lo |grep -F 'UP' >/dev/null
case "$mode" in
 complete) fixture_sha=d152917a75cf13074bb905857f23ecca717b1b99b4d3cfa926ca153b1e330764 ;;
 partial) fixture_sha=3257c045d59915fafd67734667e8450ddd3d81a12faa161aa0fb6722328172dc ;;
 *) exit 2 ;;
esac
epub="$fixtures/$mode.epub"
printf '%s  %s\n' 906675d518197a4e88eff1d349818db21e49c7979806c325b52e30e31dd22312 "$appimage" "$fixture_sha" "$epub" | sha256sum -c - > "$output/hashes.txt"
[[ $(stat -c '%s' "$appimage") == 141407999 ]]
mkdir -m 0700 "$output"/{home,config,cache,data,run}
export HOME="$output/home" XDG_CONFIG_HOME="$output/config" XDG_CACHE_HOME="$output/cache" XDG_DATA_HOME="$output/data" XDG_RUNTIME_DIR="$output/run"
# No external system-bus socket. Local D-Bus is created below.
export DBUS_SYSTEM_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/no-system-bus"
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS PULSE_SERVER SSH_AUTH_SOCK
cd "$output"
"$appimage" --appimage-extract > image.log
app="$output/squashfs-root/AppRun"
[[ -x $app ]]
# Cleanup of bounded native child processes through private namespace lifecycle is owned by the trusted runner.
exec dbus-run-session -- xvfb-run -a -s '-screen 0 1366x900x24 -nolisten tcp' /usr/bin/bash "$0" --inside-x "$app" "$epub" "$output"
