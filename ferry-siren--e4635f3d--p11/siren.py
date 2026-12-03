"""Render one Seebeck-style spindle, three pressure channels, and its rehearsal plate."""
import argparse
import json
import hashlib
from math import pi
from pathlib import Path
import re

import numpy as np
from scipy import signal
from scipy.io import wavfile

from plate import draw_plate
from publish import edition_target
from rehearsal import passage, study_audio, rehearsal_leaf


def scalar(value, low, high, label):
    if type(value) not in (float, int) or not low <= value <= high:
        raise ValueError(f"{label} 应在 {low} 与 {high} 之间")
    return value


def curve(points, duration, high, name):
    p = np.asarray(points)
    if p.dtype.kind not in "iuf":
        raise ValueError(f"{name} 节点须用数值")
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 2 or not np.isfinite(p).all():
        raise ValueError(f"{name} 需要至少两对有限时间与数值")
    if p[0, 0] != 0 or p[-1, 0] != duration or np.any(np.diff(p[:, 0]) <= 0):
        raise ValueError(f"{name} 时间须从 0 递增到 {duration} 秒")
    if np.min(p[:, 1]) < 0 or np.max(p[:, 1]) > high:
        raise ValueError(f"{name} 数值范围为 0 到 {high}")


def label(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip() or any(ord(c)<32 for c in value):
        raise ValueError(f"{key} 需要非空单行文本")


def validate_score(s):
    if not isinstance(s, dict):
        raise ValueError("曲谱应为 JSON 对象")
    for key in ("title", "subtitle"):
        label(s,key)
    duration = scalar(s["duration"], 1, 120, "总时长")
    scalar(s["initial_angle"], 0, 360, "起始角")
    curve(s["speed"], duration, 100, "转速")
    if any(not isinstance(s[key],list) or len(s[key])!=3 for key in ("rings","chapters")):
        raise ValueError("这份三章总谱需要三孔圈和三章")
    for item in [s["rings"], s["chapters"]]:
        if any(not isinstance(r,dict) for r in item):
            raise ValueError("每个圈和章节都应为 JSON 对象")
        for r in item:
            for key in ("id","name"):
                label(r,key)
        ids = [r["id"] for r in item]
        if len(set(ids)) != 3 or not all(re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", i) for i in ids):
            raise ValueError("圈或章节的 id 需是互异的英文、数字、短杠或下划线")
    for c in s["chapters"]:
        for key in ("line","cue"):
            label(c,key)
        scalar(c["start"],0,duration,"章界")
    starts = [c["start"] for c in s["chapters"]] + [duration]
    if starts[0] != 0 or not np.all(np.diff(starts) > 0):
        raise ValueError("章节起点须从 0 递增，且早于结尾")
    for r in s["rings"]:
        angles = np.asarray(r["degrees"])
        if angles.dtype.kind not in "iuf":
            raise ValueError("孔位需要数字")
        if (angles.ndim != 1 or not 1 <= len(angles) <= 128 or not np.isfinite(angles).all()
                or angles.min() < 0 or angles.max() >= 360):
            raise ValueError(f"{r['id']} 孔位应在 [0,360) 度之间")
        width = scalar(r["hole_width"], 0.1, 120, "孔宽")
        if np.min(np.diff(np.r_[np.sort(angles), angles.min()+360])) < width:
            raise ValueError(f"{r['id']} 相邻孔重叠，请分开孔中心或减小孔宽")
        scalar(r["nozzle_width"], 0.1, 120, "喷口宽")
        scalar(r["pan"], -1, 1, "声像")
        scalar(r["gain"], 0, 1, "增益")
        scalar(r["body_hz"], 100, 4500, "共振频率")
        curve(r["valve"], duration, 1, r["id"]+" 风门")
        if not re.fullmatch(r"#[a-fA-F0-9]{6}", r["color"]):
            raise ValueError("孔环色值形如 #205464")
    return s


def read_score(path):
    return validate_score(json.loads(Path(path).read_text(encoding="utf-8")))


def spindle(time, knots, initial_angle=0):
    """Exact angle in turns for a piecewise-linear speed in revolutions per second."""
    t, v = np.transpose(knots)
    delta = np.diff(t)
    turns = np.r_[initial_angle/360, initial_angle/360 + np.cumsum(delta*(v[1:]+v[:-1])/2)]
    seg = np.clip(np.searchsorted(t, time, side="right")-1, 0, len(t)-2)
    local = time-t[seg]
    return turns[seg] + local*(v[seg] + local*(v[seg+1]-v[seg])/(2*delta[seg]))


def aperture_axis(r):
    """Breakpoints of the periodic, piecewise-linear interval overlap function."""
    w, jet = r["hole_width"], r["nozzle_width"]
    outer, inner = (w+jet)/2, abs(w-jet)/2
    centers = np.asarray(r["degrees"])
    corners = (centers[:, None] + np.array([-outer,-inner,inner,outer])) % 360
    x = np.unique(np.r_[0, corners.ravel(), 360])
    distance = np.abs((x[:, None]-centers+180) % 360 - 180)
    open_area = np.minimum(np.maximum(outer-distance, 0), min(w,jet))
    return x, np.sum(open_area, axis=1)/jet


def make_tracks(score, rate, oversample):
    count = round(score["duration"]*rate)
    time = np.arange(count)/rate
    rings = score["rings"]
    widths = [aperture_axis(r) for r in rings]
    flow = np.empty((3, count*oversample), dtype=np.float32)
    # Segment only the evaluation grid. All three rings run on the same analytic clock.
    for start in range(0, count*oversample, rate):
        sl = slice(start, min(start+rate, count*oversample))
        t = np.arange(sl.start, sl.stop)/(rate*oversample)
        angle = (spindle(t, score["speed"], score["initial_angle"]) % 1)*360
        for ring, (table_x, table_y) in enumerate(widths):
            flow[ring, sl] = np.interp(angle, table_x, table_y)
    tracks = []
    for i, r in enumerate(rings):
        area = signal.resample_poly(flow[i], 1, oversample, window=("kaiser", 9.0))
        valve = np.interp(time, *np.transpose(r["valve"]))
        drive = valve*area
        # Deterministic weak broadband breath. Its amplitude follows open area.
        rng = np.random.default_rng(410+i)
        air = signal.sosfilt(signal.butter(2, [430, min(6200, rate*.44)],
                                           btype="bandpass", fs=rate, output="sos"),
                             rng.standard_normal(count))
        pressure = signal.sosfilt(signal.butter(1, 48, btype="highpass", fs=rate, output="sos"),
                                  drive)
        b, a = signal.iirpeak(r["body_hz"], 1.6, fs=rate)
        body = signal.lfilter(b, a, pressure)
        voice = r["gain"]*(0.57*pressure + 0.87*body + 0.075*drive*air)
        fade = np.minimum(1, np.minimum(time, (count-1)/rate-time)/0.012)
        tracks.append(voice*fade)
    return np.column_stack(tracks)


def pan_matrix(rings):
    angle = (np.array([r["pan"] for r in rings])+1)*pi/4
    return np.column_stack([np.cos(angle), np.sin(angle)])


def write_edition(score, dest, rate, oversample):
    voices = make_tracks(score, rate, oversample)
    pans = pan_matrix(score["rings"])
    stereo = voices @ pans
    peak = max(np.max(np.abs(stereo)), np.max(np.abs(voices)))
    gain = 0.86/max(peak, 1e-12)
    stems = np.rint(voices*(gain*32767)).astype(np.int16)
    mix = np.rint(stems.astype(float) @ pans).astype(np.int16)
    wavfile.write(dest/"dawn.wav", rate, mix)
    for i, r in enumerate(score["rings"]):
        wavfile.write(dest/("stem-"+r["id"]+".wav"), rate, stems[:, i])
    chapters = score["chapters"]
    ends = [c["start"] for c in chapters[1:]] + [score["duration"]]
    for c, end in zip(chapters, ends):
        wavfile.write(dest/("chapter-"+c["id"]+".wav"), rate,
                      mix[round(c["start"]*rate):round(end*rate)])
    (dest/"plate.svg").write_text(draw_plate(score), encoding="utf-8")
    start, length, speed, constant = passage(score)
    study, offsets = study_audio(stems,mix,pans,start,length,rate)
    wavfile.write(dest/"study.wav",rate,study)
    phase = float(spindle(start,score["speed"],score["initial_angle"])%1)*360
    leaf = rehearsal_leaf(score,[aperture_axis(r) for r in score["rings"]],
                          start,length,speed,constant,phase,offsets)
    (dest/"rehearsal.svg").write_text(leaf,encoding="utf-8")
    (dest/"score.json").write_text(json.dumps(score,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.iterdir())}
    manifest = dict(format="ferry-siren-1", rate=rate, oversample=oversample, frames=len(mix), files=files)
    (dest/"edition.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")


def render(score, dest, rate, oversample):
    validate_score(score)
    with edition_target(dest) as stage:
        write_edition(score, stage, rate, oversample)
    print(f"{dest}  ·  {round(score['duration']*rate)} frames  ·  {rate} Hz stereo  ·  {oversample}× aperture")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rate", type=int, choices=[24000, 32000, 44100, 48000], default=24000)
    parser.add_argument("--oversample", type=int, choices=[2, 4, 8], default=4)
    args = parser.parse_args()
    try:
        render(read_score(args.score), args.out, args.rate, args.oversample)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as err:
        parser.exit(2, f"曲谱或输出错误：{err}\n")


if __name__ == "__main__":
    main()
