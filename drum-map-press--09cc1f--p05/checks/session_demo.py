"""Repeat the actual reviewer pressure case, prepare a kit, edit, export and reuse."""
import argparse
import csv
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
sys.dont_write_bytecode = True
from demo import ROOT


def session(out, audio):
    out.mkdir(parents=True, exist_ok=False)
    log = []

    def invoke(argv, expected=0):
        args = list(map(str, argv))
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        shown = [arg.replace(str(out) + "/", "OUT/") for arg in args]
        log.extend(["$ " + shlex.join(shown), f"exit {result.returncode}"])
        if expected != result.returncode:
            raise RuntimeError(f"unexpected result for {shown}: {result.stderr}")
        if result.stderr.strip():
            log.append(result.stderr.replace(str(ROOT) + "/", "").strip())
        return result.stdout

    cli = ["python3","-B","drum_map.py"]
    def verify(src,dst,sheet,track=2):
        return invoke(["java","checks/Readback.java",src,dst,sheet,track,10]).strip()

    def convert(src,sheet,dst,track=2,expected=0):
        result = invoke(cli+["convert",src,"--track",track,"--channel",10,"--map",sheet,"--output",dst],
                        expected)
        if result:
            report = json.loads(result)
            (out/(dst.stem + ".json")).write_text(result)
            log.append(f"{report['status']}: {sum(x['pairs'] for x in report['keys'])} note pairs, "
                       f"{sum(x['poly_pressure'] for x in report['keys'])} pressure messages.")

    pressure = "samples/pressure.mid"
    standard = "samples/separate.csv"
    invoke(["java","checks/Readback.java",pressure,"evidence/pressure/v1.mid",standard,1,10], 1)
    convert(pressure,standard,out/"pressure.mid",1)
    log.append(verify(pressure,out/"pressure.mid",standard,1))
    selector = ["--track",2,"--channel",10,"--source-kit","samples/session-kit.csv",
                "--target-kit","samples/pedal-kit.csv"]
    song = "samples/session.mid"
    def prepare(src,dst,*reuse):
        result = invoke(cli+["prepare",src]+selector+list(reuse)+["--output",dst])
        (out/(dst.stem+"-decisions.json")).write_text(result)
        info = json.loads(result)
        log.append(f"Rows: {len(info['keys'])}; unresolved: {info['unresolved']}; "
                   f"decisions: {[(r['source'],r['reason']) for r in info['keys']]}")
        return info
    draft = out/"draft.csv"
    first = prepare(song,draft)
    assert first["unresolved"] == 1
    convert(song,draft,out/"unresolved.mid",expected=1)
    assert not (out/"unresolved.mid").exists()
    with draft.open(newline="") as src:
        rows = list(csv.DictReader(src))
    row = next(row for row in rows if row["source"] == "44")
    row.update(target="44",target_name="Pedal Hi-Hat")
    edited = out/"confirmed.csv"
    with edited.open("w", newline="") as sink:
        writer = csv.DictWriter(sink, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    log.append("Edited exactly one target in confirmed.csv: 44 Tight Foot → 44 Pedal Hi-Hat.")
    dst = out/"session.mid"
    convert(song,edited,dst)
    log.append(verify(song,dst,edited))
    next_song, next_sheet = "samples/adjacent.mid", out/"reused.csv"
    second = prepare(next_song,next_sheet,"--reuse",edited)
    assert all(r["reason"] == "reused" for r in second["keys"])
    convert(next_song,next_sheet,out/"next-song.mid")
    log.append(verify(next_song,out/"next-song.mid",next_sheet))
    if audio:
        ogg = out/"session.ogg"
        invoke(["python3","-B","checks/render.py",dst,ogg])
        info = json.loads(invoke(["ffprobe","-v","error","-show_entries","stream=codec_name,channels,sample_rate,duration",
                                  "-of","json",ogg]))
        log.append("Rendered stream: " + json.dumps(info["streams"][0]))
        # FFmpeg's volumedetect writes its measured result to stderr.
        meter = subprocess.run(["ffmpeg","-hide_banner","-i",str(ogg),"-af","volumedetect","-f","null","-"],
                               check=True, capture_output=True, text=True)
        results = [line.split("] ")[-1] for line in meter.stderr.splitlines()
                   if any(s in line for s in ["n_samples:","max_volume:","mean_volume:"])]
        results = [r for r in results if r != "n_samples: 0"]
        assert len(results) == 3 and not any("-inf" in r for r in results)
        log.extend(results)
        if os.environ.get("SDL_AUDIODRIVER"):
            invoke(["ffplay","-loglevel","error","-autoexit","-nodisp",ogg])
            log.append("Playback sink: " + os.environ["SDL_AUDIODRIVER"])
    content="\n".join(log)+"\n"
    (out/"transcript.txt").write_text(content)
    print(content,end="")


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_directory", type=Path)
    ap.add_argument("--audio",action="store_true")
    args=ap.parse_args()
    session(args.new_directory.resolve(),args.audio)
