"""Offline score projection. Work in world metres and seconds, then sample at arrival time."""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent.parent

def finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{label} 需要有限数字")
    return value

def validate(s):
    def mapping(value, field, required=()):
        if not isinstance(value, dict):
            raise ValueError(f"{field} 需要 JSON 对象")
        for key in required:
            if key not in value:
                raise ValueError(f"{field}.{key} 缺少字段")

    mapping(s, "score", ("sample_rate","duration","speed_of_sound","master_gain",
                         "door","frames","listeners","events"))
    mapping(s["door"], "door", ("closing_starts","sealed_at","closed_gain","cutoff_hz"))
    mapping(s["frames"], "frames")
    mapping(s["listeners"], "listeners", ("A","B"))
    if not isinstance(s["events"],list) or not s["events"]:
        raise ValueError("events 需要非空事件数组")
    if not s["frames"]:
        raise ValueError("frames 需要至少一个参照系")
    for label, item in s["listeners"].items():
        mapping(item, f"listeners.{label}", ("frame","side","path"))
    for index, ev in enumerate(s["events"]):
        mapping(ev, f"events[{index}]", ("id","frame","side","path","file","start","length","level"))

    fs = s["sample_rate"]
    length = finite(s["duration"], "duration")
    speed = finite(s["speed_of_sound"], "speed_of_sound")
    if type(fs) is not int or not 8000 <= fs <= 96000 or not 0 < length <= 180 or speed <= 0:
        raise ValueError("采样率、时长或声速越界")
    if not 0 < finite(s["master_gain"], "master_gain") <= 2:
        raise ValueError("主增益越界")

    def path_ok(path):
        a = np.asarray(path, dtype=float)
        if a.ndim != 2 or a.shape[1] != 3 or len(a) < 2 or not np.isfinite(a).all():
            raise ValueError("轨迹需要至少两个 [秒,x,y] 有限数值点")
        times = a[:,0]
        if times[0] != 0 or times[-1] != length or np.any(np.diff(times) <= 0):
            raise ValueError("轨迹必须从零严格递增至场景结束")
        if np.any(np.linalg.norm(np.diff(a[:,1:],axis=0),axis=1) / np.diff(times) >= speed / 8):
            raise ValueError("轨迹速度超出该直达声模型的范围")

    door = s["door"]
    if type(door.get("occlusion_enabled",True)) is not bool:
        raise ValueError("door.occlusion_enabled 需要布尔值")
    if not 0 <= finite(door["closing_starts"],"closing_starts") < finite(door["sealed_at"],"sealed_at") <= length:
        raise ValueError("门的闭合时段越界")
    if not 0 < finite(door["closed_gain"],"closed_gain") <= 1 or not 0 < finite(door["cutoff_hz"],"cutoff_hz") < fs/2:
        raise ValueError("门的透射参数越界")
    for path in s["frames"].values():
        path_ok(path)
    if set(s["listeners"]) != {"A","B"}:
        raise ValueError("需要 A 和 B 两位听者")
    ids = set()
    for item in [*s["listeners"].values(),*s["events"]]:
        if item["frame"] not in s["frames"] or item["side"] not in {"platform","train","threshold"}:
            raise ValueError("未知参照系或门侧")
        path_ok(item["path"])
    for ev in s["events"]:
        if not re.fullmatch(r"[a-z][a-z0-9_-]*",ev["id"]) or ev["id"] in ids:
            raise ValueError("事件标识不合法或重复")
        if ev["file"] != Path(ev["file"]).name or not ev["file"].endswith(".wav"):
            raise ValueError("素材应为素材目录内的 WAV 文件名")
        ids.add(ev["id"])
        if not 0 <= finite(ev["start"],"start") < length or not 0 < finite(ev["length"],"length") <= length-ev["start"]+1e-9:
            raise ValueError(f"{ev['id']} 事件时间越界")
        if not 0 < finite(ev["level"],"level") <= 2:
            raise ValueError("声源电平越界")

def position(s, entity, t):
    def interp(path):
        a = np.asarray(path)
        return np.stack([np.interp(t,a[:,0],a[:,dim]) for dim in (1,2)],axis=-1)
    return interp(s["frames"][entity["frame"]]) + interp(entity["path"])

def geometry(s, ev, listener, t):
    source = position(s, ev, t)
    arrival = t
    # Solve arrival = emission + |source(emission) - ear(arrival)| / c.
    for _ in range(7):
        delta = source - position(s, listener, arrival)
        distance = np.linalg.norm(delta, axis=-1)
        arrival = t + distance/s["speed_of_sound"]
    # Both listeners face across the tracks in the same world orientation (+x to the right).
    pan = np.clip(delta[...,0]/np.maximum(distance,.50),-.95,.95)
    theta = (pan+1)*np.pi/4
    gain = 1 / (1 + .67*np.maximum(distance-.68,0))
    door = s["door"]
    sealed = np.clip((t-door["closing_starts"])/(door["sealed_at"]-door["closing_starts"]),0,1)
    cross = ev["side"] != listener["side"] and ev["side"] != "threshold"
    closure = sealed if cross and door.get("occlusion_enabled",True) else np.zeros_like(t)
    return arrival, distance, theta, gain, closure

def project(s, ev, listener, dry, out_times):
    fs = s["sample_rate"]
    t = ev["start"] + np.arange(len(dry))/fs
    arrival, _, theta, gain, closure = geometry(s,ev,listener,t)
    low = sosfilt(butter(2,s["door"]["cutoff_hz"],fs=fs,output="sos"),dry)
    transmitted = dry*(1-closure) + s["door"]["closed_gain"]*low*closure
    mono = transmitted*gain*ev["level"]*s["master_gain"]
    return np.stack([np.interp(out_times,arrival,mono*channel,left=0,right=0)
                     for channel in (np.cos(theta),np.sin(theta))],axis=1)

def load_materials(s, directory):
    dry = {}
    hashes = {}
    for ev in s["events"]:
        path = directory / ev["file"]
        rate, samples = wavfile.read(path)
        if rate != s["sample_rate"] or samples.dtype != np.int16 or samples.ndim != 1:
            raise ValueError(f"{path.name} 需要同采样率的单声道 PCM16")
        if len(samples) != round(ev["length"]*rate):
            raise ValueError(f"{path.name} 的长度与事件谱不符")
        dry[ev["id"]] = samples.astype(float)/32767
        hashes[ev["id"]] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dry, hashes

def build(s, materials, output, only=None):
    validate(s)
    if only and only not in [ev["id"] for ev in s["events"]]:
        raise ValueError("未知事件 " + only)
    dry, hashes = load_materials(s,materials)
    fs=s["sample_rate"]
    t=np.arange(round(fs*s["duration"]))/fs
    tracks = {}
    witness = []
    for label, listener in s["listeners"].items():
        mix = np.zeros((len(t),2))
        for ev in s["events"]:
            if only and ev["id"] != only:
                continue
            mix += project(s,ev,listener,dry[ev["id"]],t)
            emit = np.unique(np.r_[np.arange(ev["start"],ev["start"]+ev["length"],.25),
                                  ev["start"]+ev["length"]-1/fs])
            arrival,dist,theta,gain,closure = geometry(s,ev,listener,emit)
            xy = position(s,ev,emit)
            ear = position(s,listener,arrival)
            for i,sec in enumerate(emit):
                values = [sec,arrival[i],*xy[i],*ear[i],dist[i],np.cos(theta[i])*gain[i],
                          np.sin(theta[i])*gain[i],closure[i]]
                witness.append([label,ev["id"],*[f"{v:.6f}" for v in values],hashes[ev["id"]]])
        if np.max(abs(mix)) >= 1:
            raise ValueError("输出超幅；请在共用事件谱降低主增益")
        tracks[label] = np.rint(mix*32767).astype("<i2")
    output.mkdir(parents=True,exist_ok=True)
    prefix = only or "side"
    for label,pcm in tracks.items():
        wavfile.write(output/f"{prefix}-{label}.wav",fs,pcm)
        print(f"{prefix}-{label}  {len(pcm)} frames  peak {np.max(np.abs(pcm.astype(int)))/32767:.4f}")
    with (output/f"{prefix}-witness.csv").open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow("listener event emit_s arrive_s source_x source_y ear_x ear_y distance_m gain_L gain_R closure dry_wav_sha256".split())
        writer.writerows(witness)

def main():
    p=argparse.ArgumentParser(description="末班车两面 · 由同一事件谱重演")
    p.add_argument("--score",type=Path, default=ROOT/"score.json")
    p.add_argument("--materials",type=Path, default=ROOT/"materials")
    p.add_argument("--out",type=Path, default=ROOT/"demo")
    p.add_argument("--solo",metavar="事件",help="只重演一个事件，保留 15 秒的绝对位置")
    args=p.parse_args()
    try:
        s=json.loads(args.score.read_text())
        build(s,args.materials,args.out,args.solo)
    except (OSError,ValueError,TypeError,KeyError,EOFError) as exc:
        p.exit(2,f"无法重演：{exc}\n")

if __name__=="__main__":
    main()
