"""Render all master, caption and source-comparison media from the original score."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from src.relay import join_scenes
from src.sound import RATE, carrier, edge_fade, flac, level, rms, speech, vocode

ROOT = Path(__file__).resolve().parent


def stereo(mono, pan):
    angle = (pan + 1) * np.pi / 4
    return mono[:, None] * np.array([np.cos(angle), np.sin(angle)])


def ms(samples):
    return round(1000 * samples / RATE)


def stamp(seconds):
    hrs, rem = divmod(seconds, 3600000)
    mins, rem = divmod(rem, 60000)
    sec, millis = divmod(rem, 1000)
    return f"{hrs:02}:{mins:02}:{sec:02}.{millis:03}"


def write_vtt(path, cues):
    parts = ["WEBVTT\n"]
    for c in cues:
        parts.append(f"{stamp(c['start_ms'])} --> {stamp(c['end_ms'])}\n{c['en']}\n{c['zh']}\n")
    path.write_text("\n".join(parts), encoding="utf-8")


def cue(start, end, english, chinese):
    return dict(start_ms=ms(start), end_ms=ms(end), en=english, zh=chinese)


def render_scene(scene, seed, tmp):
    dry_lines = [speech(line["en"], scene["voice"], tmp) for line in scene["lines"]]
    length = round(RATE * scene["lead"])
    starts = []
    for dry, line in zip(dry_lines, scene["lines"]):
        starts.append(length)
        length += len(dry) + round(RATE * line["rest"])
    end_verse = length
    length += round(RATE * scene["tail"])
    raw = carrier(scene["kind"], length, seed)
    bed = level(raw, .031)
    far = level(carrier(scene["kind"], length, seed + 1), .013)
    stage = stereo(bed, scene["pan"] * 1.5) + stereo(far, -scene["pan"])
    cues = [cue(0, starts[0], f"{scene['mark']} · {scene['name']} / {scene['opening'][0]}", scene['opening'][1])]
    audition = []
    for i,(dry, index, line) in enumerate(zip(dry_lines, starts, scene["lines"])):
        stop = index + len(dry)
        local = raw[index:stop]
        wet = vocode(dry, local, scene["bands"])
        # Equal-power handover is a written parameter for each sentence.
        blend = line["wet"] * np.pi / 2
        voice = dry * np.cos(blend) + wet * np.sin(blend)
        voice = level(voice, .112)
        stage[index:stop] += stereo(voice, scene["pan"] * (.3 + .7 * line["wet"]))
        # A short opposite-wall reflection leaves the syllables in front of the room.
        delay = round((.049 + .013 * abs(scene["pan"])) * RATE)
        stage[index+delay:stop+delay] += stereo(voice*.11, -scene["pan"])
        cues.append(cue(index, stop, f"{scene['name']} · {line['en']}", line["zh"]))
        if i == 0:
            audition = [("Dry",dry.copy()), ("Carrier",local.copy()), ("Wet",wet.copy())]
    cues.append(cue(end_verse, length, scene["closing"][0], scene["closing"][1]))
    for ch in range(2):
        edge_fade(stage[:,ch], .24)
    return stage, cues, audition


def chapter_file(path, chapters):
    rows = [";FFMETADATA1", "title=Carrier Letters — What the Building Said"]
    for ch in chapters:
        rows.extend(["[CHAPTER]","TIMEBASE=1/1000",f"START={ch['start_ms']}",
                     f"END={ch['end_ms']}",f"title={ch['title']}"])
    path.write_text("\n".join(rows)+"\n")


def caption_film(out, chapters, tmp):
    chapter_file(tmp/"chapters.ini", chapters)
    # The centre trace is driven by the final recording. Both caption lines are burned in.
    filters = ("[0:a]showwaves=s=864x94:mode=cline:rate=25:colors=0xdc855f|0x8db2a1,"
               "setpts=PTS-STARTPTS,format=rgb24,pad=960:400:48:67:color=0x101715[plate];"
               "[plate]drawtext=font=DejaVu Sans:text='CARRIER LETTERS':"
               "fontsize=18:fontcolor=0xd7ded7:x=48:y=28,"
               "subtitles=filename=captions.vtt:force_style='FontName=Noto Sans CJK SC,"
               "FontSize=25,Outline=0,Shadow=0,MarginV=30,PrimaryColour=&H00E0EBE9' [video]")
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i","master.flac","-f",
        "ffmetadata","-i",str(tmp/"chapters.ini"),"-filter_complex_threads","1","-filter_complex",filters,
        "-map","[video]","-map","0:a","-map_chapters","1","-map_metadata","1",
        "-c:v","libx264","-threads:v","1","-preset","veryfast","-crf","26","-pix_fmt","yuv420p",
        "-c:a","aac","-b:a","128k","-movflags","+faststart","captioned.mp4"],cwd=out,
        env={**os.environ,"XDG_CACHE_HOME":str(tmp)},check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"release")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    score = json.loads((ROOT/"score/letters.json").read_text())
    master, cues, chapters, comparison, labels = [], [], [], [], []
    offset = comp_offset = 0
    with tempfile.TemporaryDirectory(dir=out) as temp:
        tmp = Path(temp)
        for i,s in enumerate(score["scenes"]):
            stage, local_cues, stems = render_scene(s, score["seed"] + 100*i, tmp)
            chapters.append(dict(title=s["name"],start_ms=ms(offset),end_ms=ms(offset+len(stage))))
            for c in local_cues:
                cues.append({**c,"start_ms":c["start_ms"]+ms(offset),"end_ms":c["end_ms"]+ms(offset)})
            master.append(stage)
            offset += len(stage)
            for label, sound in stems:
                example = edge_fade(level(sound,.10), .015)
                labels.append(cue(comp_offset,comp_offset+len(example),f"{s['name']} / {label}",s["lines"][0]["en"]))
                pause = np.zeros(round((1.1 if label=="Wet" else .48)*RATE))
                comparison.extend((example,pause))
                comp_offset += len(example) + len(pause)
        join_scenes(master,score["relays"],score["seed"])
        for i,relay in enumerate(score["relays"]):
            departure = (i+1)*6-1
            arrival = departure+1
            cues[departure].update(zip(("en","zh"), relay["leaving"]))
            cues[arrival].update(en=f"{score['scenes'][i+1]['mark']} · {score['scenes'][i+1]['name']} / {relay['arriving'][0]}", zh=relay['arriving'][1])
        stereo_master = np.concatenate(master)
        # One gain across the full piece retains section-to-section dynamics.
        gain = .84 / np.max(abs(stereo_master))
        flac(out/"master.flac", stereo_master * gain)
        flac(out/"comparison.flac", np.concatenate(comparison) * .85)
        write_vtt(out/"captions.vtt",cues)
        write_vtt(out/"comparison.vtt",labels)
        (out/"timing.json").write_text(json.dumps({"rate":RATE,"frames":len(stereo_master),
            "master_peak":.84,"master_gain":float(gain),"chapters":chapters,"cues":cues,
            "comparison_cues":labels},ensure_ascii=False,indent=2)+"\n")
        caption_film(out,chapters,tmp)
    print(f"{ms(offset)/1000:.3f} s · {len(chapters)} sections · {len(cues)} cues · {len(labels)} comparison excerpts")


if __name__ == "__main__":
    main()
