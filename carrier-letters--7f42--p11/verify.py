"""Verify the release payload, and optionally play it through a captureable SDL device."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from src.sound import RATE, bank, carrier, flac, rms, vocode

ROOT = Path(__file__).resolve().parent


def check(value, description):
    if not value:
        raise ValueError(description)


def decode(path, channels):
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(path),
        "-map","0:a:0","-f","s16le","-"])
    return np.frombuffer(raw, "<i2").reshape(-1,channels)


def media_info(path):
    result = subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_chapters",
        "-show_format","-of","json",str(path)])
    return json.loads(result)


def read_vtt(path):
    lines = path.read_text(encoding="utf-8").strip().split("\n\n")
    check(lines.pop(0) == "WEBVTT","missing caption signature")
    def time(s):
        match = re.fullmatch(r"(\d\d):(\d\d):(\d\d)\.(\d{3})",s)
        check(match is not None,"bad VTT clock")
        h,m,s,milli = map(int,match.groups())
        return (((h*60+m)*60)+s)*1000+milli
    result = []
    for block in lines:
        span,en,zh = block.splitlines()
        a,b = span.split(" --> ")
        result.append(dict(start_ms=time(a),end_ms=time(b),en=en,zh=zh))
    return result


def playback(master, pcm, dest):
    with tempfile.TemporaryDirectory(dir=dest) as td:
        capture = Path(td)/"device.pcm"
        env = {**os.environ, "SDL_AUDIODRIVER":"disk","SDL_VIDEODRIVER":"dummy",
               "SDL_DISKAUDIOFILE":str(capture)}
        # ffplay may stop at EOF before its device emits the last callback. Queue a
        # separate silence file after the actual FLAC so the complete master plays.
        directory = Path(td)
        (directory/"piece.flac").symlink_to(master.resolve())
        flac(directory/"postroll.flac", np.zeros((RATE,2)))
        (directory/"playlist.txt").write_text("ffconcat version 1.0\nfile piece.flac\nfile postroll.flac\n")
        run = subprocess.run(["ffplay","-hide_banner","-nostats","-nodisp","-autoexit",
            "-f","concat","playlist.txt"],cwd=directory,
            env=env,capture_output=True,timeout=90,check=True)
        captured = capture.read_bytes()
    source = pcm.tobytes()
    # Search the actual callback stream, ignoring startup/tail device silence.
    begin = captured.find(source)
    check(begin >= 0,"player did not emit complete stereo PCM in order")
    return {"player":"ffplay + SDL disk audio device","stdout_exit":run.returncode,
            "driver_message":next(l.strip() for l in run.stderr.decode().splitlines() if "disk i/o" in l),
            "matched_pcm_bytes":len(source),"captured_pcm_bytes":len(captured),
            "leading_device_frames":begin//4,"pcm_sha256":hashlib.sha256(source).hexdigest()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--release",type=Path,default=ROOT/"release")
    cli.add_argument("--playback",action="store_true")
    cli.add_argument("--save",type=Path)
    args = cli.parse_args()
    base = args.release.resolve()
    meta = json.loads((base/"timing.json").read_text())
    score = json.loads((ROOT/"score/letters.json").read_text())
    pcm = decode(base/"master.flac",2)
    comp = decode(base/"comparison.flac",1)[:,0].astype(float)/32768
    x = pcm.astype(float)/32768
    info = media_info(base/"master.flac")["streams"][0]
    check(info["channels"] == 2 and int(info["sample_rate"]) == RATE,"unexpected master format")
    check(len(x)==meta["frames"] and len(x)/RATE>40,"master length mismatch")
    check(.78 < np.max(abs(x)) < .96 and rms(x[:,0]-x[:,1])>.01,"peak or stereo separation failed")
    check(np.max(abs(x.mean(axis=0)))<.002,"DC offset")
    cues = read_vtt(base/"captions.vtt")
    check(cues==meta["cues"] and len(cues)==18,"master cue structure")
    previous = 0
    for i,c in enumerate(cues):
        check(previous <= c["start_ms"] < c["end_ms"] <= round(len(x)/RATE*1000),"VTT cue bounds")
        previous = c["end_ms"]
    for i,s in enumerate(score["scenes"]):
        section = cues[i*6+1:i*6+5]
        check([q["en"].split(" · ",1)[-1] for q in section] == [l["en"] for l in s["lines"]],"English text drift")
        check([q["zh"] for q in section] == [l["zh"] for l in s["lines"]],"Chinese text drift")
    film = media_info(base/"captioned.mp4")
    streams = {s["codec_type"]:s for s in film["streams"]}
    check(streams["video"]["codec_name"]=="h264" and streams["audio"]["channels"]==2,"film streams")
    check(abs(float(streams["audio"]["duration"])-len(x)/RATE)<.01,"film duration")
    check(abs(float(streams["video"]["start_time"]))<.001 and
          abs(float(streams["video"]["duration"])-len(x)/RATE)<.041,
          "video must begin with the audio and end within one frame")
    check([s["tags"]["title"] for s in film["chapters"]]==[s["name"] for s in score["scenes"]],"chapters")
    for real, written in zip(film["chapters"],meta["chapters"]):
        check(abs(float(real["start_time"])*1000-written["start_ms"])<1,"chapter offset")
    comparisons = read_vtt(base/"comparison.vtt")
    check(comparisons==meta["comparison_cues"] and len(comparisons)==9,"A/B cue counts")
    comp_data = []
    for i,s in enumerate(score["scenes"]):
        parts = []
        for j,label in enumerate(("Dry","Carrier","Wet")):
            q = comparisons[i*3+j]
            check(q["en"] == s["name"]+" / "+label,"solo legend order")
            a,b = (round(q[k]*RATE/1000) for k in ("start_ms","end_ms"))
            parts.append(comp[a:b])
        n = min(map(len,parts))
        dry,c,w = (p[:n] for p in parts)
        def env(p):
            frame = p[:n//480*480].reshape(-1,480)
            return np.sqrt(np.mean(frame**2,axis=1))
        corr = float(np.corrcoef(env(dry),env(w))[0,1])
        # An unmodulated carrier or a dry passthrough invalidates the comparison.
        same = float(abs(np.corrcoef(dry,w)[0,1]))
        check(corr>.72 and same<.6 and rms(c-w)>.06,"source separation or speech rhythm")
        comp_data.append(dict(section=s["name"],envelope_correlation=corr,dry_wet_waveform_correlation=same))
    silence = np.zeros(2400)
    seed = carrier("duct",len(silence),551)
    check(np.count_nonzero(vocode(silence,seed))==0,"silent modulator leaks")
    check(np.count_nonzero(vocode(seed,silence))==0,"silent carrier leaks")
    check(np.max(np.abs(bank(32).sum(axis=0)-1))<1e-9,"bank does not cover spectrum")
    report = {"frames":len(x),"seconds":len(x)/RATE,"peak":float(np.max(abs(x))),
        "channel_dc":x.mean(axis=0).tolist(),"side_difference_rms":float(rms(x[:,0]-x[:,1])),
        "sections":len(film["chapters"]),"master_cues":len(cues),"solo_cues":len(comparisons),
        "solo_checks":comp_data,"files_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(base.iterdir()) if p.is_file()}}
    if args.playback:
        (ROOT/".work").mkdir(exist_ok=True)
        report["playback"]=playback(base/"master.flac",pcm,ROOT/".work")
    if args.save:
        args.save.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))


if __name__ == "__main__":
    main()
