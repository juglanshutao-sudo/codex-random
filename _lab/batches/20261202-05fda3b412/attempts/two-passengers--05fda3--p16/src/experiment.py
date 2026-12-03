"""Two position cues under train/door interventions, plus a randomized listening handout."""
import argparse
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import secrets
import shutil
import tempfile

import numpy as np
from render import ROOT, build, load_materials, project, validate

WINDOWS = {"steps": (10.30, 13.50, "A"), "wheels": (13.50, 14.80, "B")}

def variant(score, moving, closed):
    scene = copy.deepcopy(score)
    if not moving:
        frame = score["frames"]["train"]
        scene["frames"]["train"] = [[0, *frame[0][1:]], [score["duration"], *frame[0][1:]]]
    scene["door"]["occlusion_enabled"] = closed
    validate(scene)
    return scene

def levels(score, dry):
    """Signed cue is A-B for steps, B-A for wheels; use the same RMS calibration."""
    fs = score["sample_rate"]
    rows = []
    for event in score["events"]:
        cue = event["id"]
        if cue not in WINDOWS:
            continue
        start, end, near = WINDOWS[cue]
        times = np.arange(round(start*fs), round(end*fs)) / fs
        db = {}
        for label in "AB":
            sound = project(score, event, score["listeners"][label], dry[cue], times)
            energy = np.mean(sound**2)
            if energy <= 0:
                raise ValueError(f"静音无法计算差值：{cue} / {label}")
            db[label] = 10*math.log10(energy)
        signed = db["A"] - db["B"]
        rows.append({"cue":cue, "start_s":start, "end_s":end, "A_dbfs":db["A"], "B_dbfs":db["B"],
                     "favored":near, "contrast_db":signed if near=="A" else -signed})
    return rows

def save_csv(path, rows):
    with path.open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:f"{v:.6f}" if isinstance(v,float) else v for k,v in row.items()})

def matrix(out, audio=False):
    original = json.loads((ROOT/"score.json").read_text())
    validate(original)
    dry, hashes = load_materials(original, ROOT/"materials")
    all_rows = []
    effects = []
    cells = {}
    out.mkdir(parents=True,exist_ok=True)
    for moving in (False,True):
        for closed in (False,True):
            name = ("depart" if moving else "park") + "-" + ("seal" if closed else "open")
            scene = variant(original,moving,closed)
            for row in levels(scene,dry):
                cells[moving,closed,row["cue"]] = row["contrast_db"]
                all_rows.append({"scene":name, **row, "dry_sha256":hashes[row["cue"]]})
            if audio:
                build(scene,ROOT/"materials",out/name)
    for cue in WINDOWS:
        base = cells[False,False,cue]
        move_open = cells[True,False,cue] - base
        door_park = cells[False,True,cue] - base
        move_seal = cells[True,True,cue] - cells[False,True,cue]
        door_depart = cells[True,True,cue] - cells[True,False,cue]
        effects.append({"cue":cue, "baseline_db":base,"move_given_open_db":move_open,
                        "door_given_park_db":door_park,"move_given_seal_db":move_seal,
                        "door_given_depart_db":door_depart,"interaction_db": move_seal-move_open,
                        "normal_db":cells[True,True,cue]})
    save_csv(out/"matrix.csv",all_rows)
    save_csv(out/"effects.csv",effects)
    return all_rows, effects

def blind_pack(output):
    """Publish an entire new session together, never mix an existing key with new tracks."""
    if output.exists():
        raise ValueError(f"盲听包目标已存在，请选择新目录：{output}")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp)/"session"
        handout = root/"handout"
        host = root/"host"
        handout.mkdir(parents=True)
        host.mkdir()
        key = {}
        roles = ["A","B"]
        secrets.SystemRandom().shuffle(roles)
        for name,role in zip(("X","Y"),roles):
            file = handout/f"{name}.wav"
            shutil.copyfile(ROOT/"demo"/f"side-{role}.wav",file)
            key[name] = {"side":role, "location":"月台" if role=="A" else "车厢",
                         "sha256":hashlib.sha256(file.read_bytes()).hexdigest()}
        (handout/"听前读我.txt").write_text(
            "门合上以后 · 盲听纸条\n\n请保持同一播放器音量。由主持人指定先听 X 或 Y，再听另一条。\n"
            "分别写下你觉得自己在哪里、听到的最后一声脚步在关门前还是后，以及支持判断的时刻。\n"
            "两面答完再折为单声道复听，圈出失去的线索。\n\n"
            "实际顺序 ________\n第一面的位置 ________  脚步 ________  依据 ________\n"
            "第二面的位置 ________  脚步 ________  依据 ________\n单声道变化 __________________\n")
        (host/"key.json").write_text(json.dumps(key,ensure_ascii=False,indent=2)+"\n")
        (host/"主持说明.txt").write_text(
            "仅分发同级 handout 目录。交替给参与者指定 X→Y 与 Y→X，答完两面才核对 key.json。\n"
            "两面共用的最后一步都在门闭合后。分别记位置与先后两项，并保留受试者标出的依据。\n"
            "本包没有收集任何听众结果。\n")
        root.rename(output)

def main():
    cli = argparse.ArgumentParser(description="《门合上以后》线索分解与盲听材料")
    sub = cli.add_subparsers(dest="command",required=True)
    m = sub.add_parser("matrix",help="按 2×2 实际重演脚步、轮声，输出四格与交互项")
    m.add_argument("--audio",action="store_true",help="另外导出四格完整的双面 WAV 与见证")
    m.add_argument("--out",required=True,type=Path)
    b = sub.add_parser("blind",help="为原作创建新的随机盲听包，答案在独立 host 目录")
    b.add_argument("--out",required=True,type=Path)
    args=cli.parse_args()
    try:
        if args.command=="blind":
            blind_pack(args.out)
            print("听众材料",args.out/"handout","｜主持密钥",args.out/"host"/"key.json")
        else:
            _, effects=matrix(args.out,args.audio)
            for row in effects:
                print(f"{row['cue']}: normal {row['normal_db']:+.3f} dB, "
                      f"motion (sealed) {row['move_given_seal_db']:+.3f} dB, "
                      f"door (departing) {row['door_given_depart_db']:+.3f} dB, "
                      f"interaction {row['interaction_db']:+.3f} dB")
    except (OSError,ValueError,KeyError) as exc:
        cli.exit(2,f"无法生成：{exc}\n")

if __name__=="__main__":
    main()
