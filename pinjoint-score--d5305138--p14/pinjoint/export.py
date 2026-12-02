"""Transactional score export, explicit external encoder failures and provenance."""
from __future__ import annotations
import csv
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from PIL import Image
from . import __version__
from .score import validate, ScoreError
from .engine import sample
from .render import build_scene, contact_sheet
from .audit import audit

FORMATS={"svg","png","gif","mp4","sheet"}


def _json(path,value,compact=False):
    path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=None if compact else 2,separators=(",",":") if compact else None)+"\n",encoding="utf-8")


def _run(command,label):
    try:
        result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,check=False)
    except OSError as e:
        raise ScoreError(f"{label}: cannot start {command[0]}; install FFmpeg or omit this format") from e
    if result.returncode:
        raise ScoreError(f"{label} failed (exit {result.returncode}): {result.stderr[-1600:]}")
    return result


def export_score(score,out,*,start=0.0,end=None,fps=None,formats=("svg","gif","mp4","sheet"),diagnostic=False,overwrite=False,loose_svg=False):
    validate(score)
    formats=set(formats)
    if not formats or not formats<=FORMATS:
        raise ScoreError("formats: choose a comma-separated subset of svg,png,gif,mp4,sheet")
    out=Path(out)
    if out.exists() and not overwrite:
        raise ScoreError(f"{out} exists; select a new export directory or use --force")
    if out.exists() and not out.is_dir():
        raise ScoreError(f"{out}: export path must be a directory")
    # Refuse replacing an arbitrary directory with --force: only our own exports.
    if out.exists() and not (out/"manifest.json").is_file():
        raise ScoreError(f"{out}: --force only replaces an existing Pinjoint export with manifest.json")
    if "mp4" in formats and not shutil.which("ffmpeg"):
        raise ScoreError("MP4 requires ffmpeg on PATH; install it or omit mp4 from --formats")
    fps=score["fps"] if fps is None else fps
    if not isinstance(fps,int) or isinstance(fps,bool) or not 1<=fps<=120:
        raise ScoreError("fps: expected integer 1–120")
    end=score["duration"] if end is None else end
    frames=sample(score,start=start,end=end,fps=fps)
    out.parent.mkdir(parents=True,exist_ok=True)
    # Work beside the destination and only publish a complete export.
    with tempfile.TemporaryDirectory(prefix=".pinjoint-export-",dir=out.parent) as temp:
        work=Path(temp)/"result"; work.mkdir()
        _json(work/"recipe.json",score)
        _json(work/"poses.json",frames,compact=True)
        report=audit(score,frames)
        _json(work/"audit.json",report)
        with (work/"diagnostics.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f)
            writer.writerow(["frame","time","chain","locked","status","target_x","target_y","actual_x","actual_y","residual","authored_residual","root_correction"])
            for frame in frames:
                for name,c in frame["chains"].items():
                    writer.writerow([frame["frame"],frame["time"],name,c["locked"],c["status"],*c["target"],*c["points"][-1],c["residual"],c["authored_residual"],frame["contact"]["root_correction"]])
        raster_dir=Path(temp)/"raster"; raster_dir.mkdir()
        svg_dir=work/"svg"
        if "svg" in formats: svg_dir.mkdir()
        png_dir=work/"png"
        if "png" in formats: png_dir.mkdir()
        raster_needed=bool(formats & {"png","mp4","gif"})
        for index,pose in enumerate(frames):
            if not raster_needed and "svg" not in formats: break
            scene=build_scene(score,pose,diagnostic=diagnostic)
            if "svg" in formats:
                (svg_dir/f"frame-{index:06d}.svg").write_text(scene.svg(),encoding="utf-8")
            if raster_needed:
                im=scene.png()
                im.save(raster_dir/f"frame-{index:06d}.png")
                if "png" in formats: shutil.copy2(raster_dir/f"frame-{index:06d}.png",png_dir/f"frame-{index:06d}.png")
        if "svg" in formats and not loose_svg:
            with zipfile.ZipFile(work/"svg-frames.zip","w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
                for path in sorted(svg_dir.glob("*.svg")):
                    z.write(path,"svg/"+path.name)
            # A readily opened representative frame accompanies the sequence.
            shutil.copy2(svg_dir/f"frame-{len(frames)//2:06d}.svg",work/"representative.svg")
            shutil.rmtree(svg_dir)
        if "sheet" in formats:
            contact_sheet(score,frames,diagnostic=diagnostic).save(work/"contact-sheet.png")
        if "gif" in formats:
            # A shared palette avoids per-frame palette flicker. GIF centisecond
            # durations are distributed so total timing stays within 10 ms.
            palette=Image.new("RGB",(320,240))
            montage=Image.new("RGB",(320*4,240))
            for k in range(4):
                idx=round(k*(len(frames)-1)/3)
                with Image.open(raster_dir/f"frame-{idx:06d}.png") as im:
                    im.thumbnail((320,240)); montage.paste(im,(320*k,0))
            pal=montage.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
            gifs=[]
            for path in sorted(raster_dir.glob("*.png")):
                with Image.open(path) as im:
                    im.thumbnail((800,576))
                    gifs.append(im.convert("RGB").quantize(palette=pal,dither=Image.Dither.NONE))
            durations=[10*(round((i+1)*100/fps)-round(i*100/fps)) for i in range(len(gifs))]
            gifs[0].save(work/"animation.gif",save_all=True,append_images=gifs[1:],duration=durations,loop=0,optimize=False,disposal=2)
        if "mp4" in formats:
            command=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate",str(fps),"-i",str(raster_dir/"frame-%06d.png"),
                     "-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-pix_fmt","yuv420p","-crf","19","-movflags","+faststart",str(work/"animation.mp4")]
            _run(command,"MP4 encoding")
            _run(["ffmpeg","-v","error","-i",str(work/"animation.mp4"),"-f","null","-"],"MP4 full decode")
            if shutil.which("ffprobe"):
                probe=_run(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration","-of","json",str(work/"animation.mp4")],"Video inspection")
                _json(work/"video-probe.json",json.loads(probe.stdout))
        settings={"start":start,"end":end,"fps":fps,"formats":sorted(formats),"diagnostic":diagnostic,"loose_svg":loose_svg}
        manifest={"format":"pinjoint-export/v1","tool_version":__version__,"title":score.get("title","Untitled"),"settings":settings,
                  "first_score_time":frames[0]["time"],"last_score_time":frames[-1]["time"],"frame_count":len(frames),
                  "encoded_duration":len(frames)/fps,"range_semantics":"global frame grid, start inclusive/end exclusive; prefix solved for deterministic continuity",
                  "source_sha256":hashlib.sha256((work/"recipe.json").read_bytes()).hexdigest(),
                  "audit_passed":report["passed"],"files":{}}
        for path in sorted(work.rglob("*")):
            if path.is_file():
                manifest["files"][path.relative_to(work).as_posix()]={"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
        _json(work/"manifest.json",manifest)
        if out.exists():
            # The existing export remains untouched until encoding and verification succeeded.
            backup=Path(temp)/"previous"; out.rename(backup)
        try:
            work.rename(out)
        except OSError:
            if "backup" in locals() and backup.exists() and not out.exists():
                backup.rename(out)
            raise
    return manifest


def reopen_export(path):
    from .score import load
    path=Path(path)
    try:
        manifest=json.loads((path/"manifest.json").read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as e:
        raise ScoreError(f"Cannot read export manifest in {path}: {e}") from e
    if manifest.get("format")!="pinjoint-export/v1":
        raise ScoreError("Unrecognized export manifest")
    recipe=path/"recipe.json"
    if hashlib.sha256(recipe.read_bytes()).hexdigest()!=manifest.get("source_sha256"):
        raise ScoreError("recipe.json differs from the exported recipe; render that edited score directly")
    return load(recipe),manifest["settings"]
