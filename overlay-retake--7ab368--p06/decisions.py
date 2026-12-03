"""Apply edition-bound, editor-supplied retakes and preserve their evidence."""
import hashlib
import json
from pathlib import Path
import subprocess

from book import clock, require


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def apply(old, rows, path, expected):
    spec = json.loads(path.read_text(encoding="utf8"))
    require(isinstance(spec, dict) and set(spec) == {"old_sha256", "new_sha256", "decisions"}
            and all(spec[k] == expected[k] for k in expected), "裁决文件与两版 EPUB 指纹不一致")
    decisions = spec["decisions"]
    require(isinstance(decisions, list), "decisions 应是数组")
    by_target = {r["target"]: r for r in rows}
    seen, checked = set(), {}
    for entry in decisions:
        require(isinstance(entry, dict), "无效裁决记录")
        target = entry.get("target")
        require(isinstance(target,str) and target in by_target and target not in seen, "未知或重复目标")
        seen.add(target)
        row = by_target[target]
        action, note = entry.get("action"), entry.get("note")
        require(isinstance(note,str) and note.strip(), "裁决需要复听理由")
        fields = {"target","note","action"}
        if action == "REUSE":
            require(set(entry) == fields | {"source"}, "复用裁决需要旧锚点")
            candidate = next((c for c in row["candidates"] if c["source"] == entry["source"]), None)
            require(candidate, "旧录音不属于此段可复听的候选")
            row.update(clips=candidate["clips"], source=candidate["source"])
        elif action == "RECORDED":
            require(set(entry) == fields | {"file","sha256","begin","end"}, "新录音需要文件、指纹和起止点")
            file = (path.parent / entry["file"]).resolve()
            require(file.is_relative_to(path.parent.resolve()), "新录音须位于裁决目录内")
            if file not in checked:
                raw = file.read_bytes()
                require(sha(raw) == entry["sha256"], "新录音指纹不一致")
                info = subprocess.run(["ffprobe","-v","error","-select_streams","a","-show_entries",
                                       "stream=codec_name:format=duration,format_name","-of","json",str(file)],
                                      capture_output=True, text=True)
                require(info.returncode == 0, "无法解码新录音")
                media = json.loads(info.stdout)
                fmt = media["format"]["format_name"].split(",")
                codec = [s["codec_name"] for s in media["streams"]]
                mime = ("audio/mpeg" if "mp3" in fmt and codec == ["mp3"] else
                        "audio/mp4" if "mp4" in fmt and codec == ["aac"] else None)
                require(mime, "新录音须单轨 MP3 或 AAC/MP4")
                key = "pickup:"+entry["sha256"]
                old.files[key] = raw
                old.types[key] = mime
                checked[file] = (entry["sha256"], key, clock(media["format"]["duration"]))
            digest, key, duration = checked[file]
            require(digest == entry["sha256"], "重复文件的指纹不一致")
            require(0 <= clock(entry["begin"]) < clock(entry["end"]) <= duration, "裁决时段超出实际录音")
            row.update(clips=[dict(audio=key,begin=entry["begin"],end=entry["end"])],source=None)
        elif action == "RECORD":
            require(set(entry) == fields, "要求重录的裁决无需旧录音")
            row.update(clips=[],source=None)
        else:
            raise ValueError("裁决 action 应为 REUSE、RECORDED 或 RECORD")
        row.update(action=action, reason=note, decision=entry)
    chosen = [r["source"] for r in rows if r["action"] == "REUSE"]
    require(len(chosen) == len(set(chosen)), "同一旧片段不可分配到多个新锚点")
