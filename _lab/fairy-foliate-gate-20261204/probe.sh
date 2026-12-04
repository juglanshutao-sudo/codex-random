#!/usr/bin/env bash
set -euo pipefail
if [[ ${1-} == --inside-x ]]; then
  shift
  epub=$1; out=$2; controls=$3
  cd "$out"
  cleanup() {
    if [[ -n ${rec-} ]]; then kill -INT "$rec" 2>/dev/null || true; wait "$rec" || true; fi
    if [[ -n ${reader-} ]]; then kill "$reader" 2>/dev/null || true; wait "$reader" || true; fi
    pulseaudio --kill >/dev/null 2>&1 || true
  }
  trap cleanup EXIT
  pulseaudio --daemonize=yes --exit-idle-time=-1 -n \
    --load="module-native-protocol-unix socket=$XDG_RUNTIME_DIR/pulse.sock auth-anonymous=0" \
    --load="module-null-sink sink_name=qa_sink"
  export PULSE_SERVER="unix:$XDG_RUNTIME_DIR/pulse.sock" PULSE_SINK=qa_sink
  pactl list short sinks > sinks.tsv
  pactl list short sources > sources.tsv
  grep -F qa_sink.monitor sources.tsv >/dev/null
  /usr/bin/foliate "$epub" >reader.out 2>reader.err &
  reader=$!
  declare -a wins=()
  for ((i=0;i<30;i++)); do
    kill -0 "$reader" || { echo BLOCKED_reader_exited; exit 4; }
    mapfile -t wins < <(xdotool search --all --onlyvisible --pid "$reader" --name '^Harbour field notes$' || true)
    [[ ${#wins[@]} == 1 ]] && break
    sleep 1
  done
  [[ ${#wins[@]} == 1 ]] || { echo BLOCKED_no_unambiguous_book_window; exit 4; }
  wid=${wins[0]}
  xdotool getwindowname "$wid" > window-title.txt
  printf '%s\n' OPEN_ONLY_NOT_PLAYBACK_CERTIFIED > gate.status
  xdotool windowmove "$wid" 0 0
  xdotool windowsize "$wid" 1200 750
  xdotool windowfocus --sync "$wid"
  test "$(xdotool getwindowfocus)" = "$wid"
  # Renderer must be an actual WebKit descendant with enforced seccomp and no opt-outs.
  /usr/bin/python3 - "$reader" > renderer-security.json <<'PY'
import json,pathlib,sys
reader=int(sys.argv[1]); rows={}
for p in pathlib.Path('/proc').iterdir():
 if not p.name.isdecimal(): continue
 try:
  d=dict(l.split(':',1) for l in (p/'status').read_text().splitlines() if ':' in l)
  if int(d['Uid'].split()[0])!=int(pathlib.Path('/proc/self').stat().st_uid): continue
  a=(p/'cmdline').read_bytes().decode(errors='replace').strip('\0').split('\0')
  rows[int(p.name)]={'ppid':int(d['PPid']), 'argv':a, 'seccomp':d.get('Seccomp','').strip(),
    'nnp':d.get('NoNewPrivs','').strip()}
 except (OSError,ValueError,KeyError): continue
desc={reader}
while True:
 new=desc|{pid for pid,row in rows.items() if row['ppid'] in desc}
 if new==desc: break
 desc=new
data=[{'pid':n,**rows[n]} for n in sorted(desc) if n in rows]
bad={'--no-sandbox','--disable-seccomp-filter-sandbox','--disable-namespace-sandbox','--disable-setuid-sandbox'}
print(json.dumps(data,indent=2))
assert not any(x.split('=',1)[0] in bad for d in data for x in d['argv'])
web=[d for d in data if d['argv'] and d['argv'][0].endswith('/WebKitWebProcess')]
assert web and all(d['seccomp']=='2' and d['nnp']=='1' for d in web), 'native web-process isolation not evidenced'
PY
  date -u +%FT%T.%NZ > capture-start.utc
  ffmpeg -hide_banner -loglevel warning -y -thread_queue_size 1024 \
    -f x11grab -framerate 24 -video_size 1366x900 -i "${DISPLAY}.0" \
    -thread_queue_size 1024 -f pulse -i qa_sink.monitor -c:v libx264 -preset ultrafast -crf 18 -c:a flac \
    capture.mkv >capture.out 2>capture.err &
  rec=$!
  # Matroska can buffer initial clusters while the sink is silent. Check live
  # recorder before using the native UI, and validate the real file after flush.
  sleep 1
  kill -0 "$rec" || { echo BLOCKED_recorder_exited; exit 4; }
  rc=0
  timeout --kill-after=5 70 /usr/bin/python3 "$controls" "$reader" "$wid" "$out" > controls.log 2>&1 || rc=$?
  kill -INT "$rec"; wait "$rec" || true
  unset rec
  ffprobe -v error -show_format -show_streams -of json capture.mkv > capture.ffprobe.json
  grep -F '"codec_type": "audio"' capture.ffprobe.json >/dev/null
  grep -F '"codec_type": "video"' capture.ffprobe.json >/dev/null
  [[ $rc == 0 ]] || { echo BLOCKED_native_MO_control; exit 4; }
  printf '%s\n' CAPTURE_READY_NOT_PLAYBACK_CERTIFIED > gate.status
  exit 0
fi
(( EUID != 0 && $# == 6 )) || exit 2
expected=$1; fixtures=$(realpath "$2"); mode=$3; out=$(realpath -m "$4"); controls=$(realpath "$5"); separated_sha=$6
[[ $(uname -m) == x86_64 && $(readlink /proc/self/ns/net) == "$expected" ]] || exit 4
[[ ! -v WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS && ! -v SPEECHD_ADDRESS ]] || exit 4
[[ $(dpkg-query -W -f='${Version}' foliate) == '4.~really3.1.1-1' ]] || exit 4
[[ ! -e $out ]]
mkdir "$out"
dpkg-query -W foliate gir1.2-webkit-6.0 libwebkitgtk-6.0-4 bubblewrap > "$out/versions.tsv"
{ ip -o link show; ip -o -4 route show table all; ip -o -6 route show table all; } > "$out/network.txt"
[[ $(ip -o link show | awk -F': ' '{print $2}') == lo ]]
[[ -z $(ip -4 route show table all default) && -z $(ip -6 route show table all default) ]]
awk '$1=="default" {exit 1} {for(i=1;i<NF;i++) if($i=="dev" && $(i+1)!="lo") exit 1}' "$out/network.txt"
ip -o link show up dev lo | grep -F UP >/dev/null
case "$mode" in
 complete) sha=d152917a75cf13074bb905857f23ecca717b1b99b4d3cfa926ca153b1e330764 ;;
 partial) sha=3257c045d59915fafd67734667e8450ddd3d81a12faa161aa0fb6722328172dc ;;
 separated) [[ $separated_sha =~ ^[0-9a-f]{64}$ ]] || exit 4; sha=$separated_sha ;;
 full) sha=663383c9557cd611efdaef4ccccb58bcf2f20376de426cc0d6e9caafd4896f73 ;;
 *) exit 2 ;;
esac
epub="$fixtures/$mode.epub"
printf '%s  %s\n' "$sha" "$epub" | sha256sum -c - > "$out/hashes.txt"
mkdir -m 0700 "$out"/{home,config,cache,data,run}
export HOME="$out/home" XDG_CONFIG_HOME="$out/config" XDG_CACHE_HOME="$out/cache" XDG_DATA_HOME="$out/data" XDG_RUNTIME_DIR="$out/run"
export DBUS_SYSTEM_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/no-system-bus" GDK_BACKEND=x11 GSK_RENDERER=cairo GTK_A11Y=atspi
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS PULSE_SERVER SSH_AUTH_SOCK
# Existing private /run,/tmp,/dev/shm block external host services. No TTS package should be staged.
exec dbus-run-session -- xvfb-run -a -s '-screen 0 1366x900x24 -nolisten tcp' /usr/bin/bash "$0" --inside-x "$epub" "$out" "$controls"
