"""Transactional score export, explicit external encoder failures and provenance."""
from __future__ import annotations
import csv
import hashlib
import json
import math
import re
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
from .audit import audit, validate_pose_records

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


def _strict_read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda token: (_ for _ in ()).throw(ScoreError(f"{path.name}: forbidden JSON number {token}")))
    except (OSError,json.JSONDecodeError) as e:
        raise ScoreError(f"Cannot read {path}: {e}") from e


def verify_existing_export(path):
    """Validate export ownership/content, including every unowned directory entry.

    The manifest is not an authenticity token. Complete content consistency and
    an exact inventory establish the limited set of files we may replace.
    """
    from .score import load, number
    path=Path(path)
    if path.is_symlink() or not path.is_dir():raise ScoreError(f"{path}: refusing non-directory or symlink export")
    manifest_path=path/"manifest.json"
    if manifest_path.is_symlink():raise ScoreError("Refusing symlink manifest")
    m=_strict_read(manifest_path)
    if not isinstance(m,dict) or m.get("format")!="pinjoint-export/v1":raise ScoreError("--force requires a recognized complete Pinjoint export")
    files=m.get("files");settings=m.get("settings")
    if not isinstance(files,dict) or not isinstance(settings,dict):raise ScoreError("Incomplete Pinjoint export manifest")
    required={"recipe.json","poses.json","audit.json","diagnostics.csv"}
    if not required<=set(files):raise ScoreError("Pinjoint manifest lacks required generated files")
    allowed={"recipe.json","poses.json","audit.json","diagnostics.csv","contact-sheet.png","animation.gif","animation.mp4","video-probe.json","svg-frames.zip","representative.svg"}
    dirs=set();expected=set(files)|{"manifest.json"}
    for name,entry in files.items():
        if not isinstance(name,str) or (name not in allowed and not re.fullmatch(r"(?:svg/frame-[0-9]{6}\.svg|png/frame-[0-9]{6}\.png)",name)):
            raise ScoreError(f"Manifest includes non-generated or unsafe path: {name!r}")
        if not isinstance(entry,dict) or isinstance(entry.get("bytes"),bool) or not isinstance(entry.get("bytes"),int) or entry["bytes"]<0 or not isinstance(entry.get("sha256"),str) or not re.fullmatch(r"[a-f0-9]{64}",entry["sha256"]):
            raise ScoreError(f"Invalid manifest entry for {name}")
        p=path/name
        if p.is_symlink() or not p.is_file():raise ScoreError(f"Missing/non-regular export file: {name}")
        if p.stat().st_size!=entry["bytes"] or hashlib.sha256(p.read_bytes()).hexdigest()!=entry["sha256"]:
            raise ScoreError(f"Modified export file {name}; use a new output directory")
        if '/' in name:dirs.add(name.split('/')[0])
    actual=set()
    for p in path.rglob('*'):
        rel=p.relative_to(path).as_posix()
        if p.is_symlink():raise ScoreError(f"Symlink in export: {rel}")
        if p.is_file():actual.add(rel)
        elif p.is_dir():
            if rel not in dirs:raise ScoreError(f"Foreign directory in export: {rel}; use a new output directory")
        else:raise ScoreError(f"Non-regular entry in export: {rel}")
    if actual!=expected:raise ScoreError(f"Foreign or missing export files: {sorted(actual^expected)}; use a new output directory")
    score=load(path/"recipe.json")
    if m.get("source_sha256")!=files["recipe.json"]["sha256"]:raise ScoreError("Recipe identity differs from manifest")
    poses=_strict_read(path/"poses.json");validate_pose_records(score,poses)
    if not isinstance(m.get('tool_version'),str) or not m['tool_version']:raise ScoreError('Missing tool version')
    if not isinstance(m.get('frame_count'),int) or isinstance(m['frame_count'],bool) or m['frame_count']!=len(poses):raise ScoreError('Manifest frame count mismatch')
    for key in ('first_score_time','last_score_time','encoded_duration'):number(m.get(key),'manifest.'+key)
    fps=settings.get('fps')
    if not isinstance(fps,int) or isinstance(fps,bool) or not 1<=fps<=120:raise ScoreError('Invalid export fps')
    start=number(settings.get('start'),'settings.start');end=number(settings.get('end'),'settings.end')
    if not 0<=start<end<=score['duration']:raise ScoreError('Invalid saved export range')
    if settings.get('diagnostic') not in (True,False) or not isinstance(settings.get('diagnostic'),bool) or not isinstance(settings.get('loose_svg'),bool):raise ScoreError('Invalid export flags')
    formats=settings.get('formats')
    if not isinstance(formats,list) or not formats or any(not isinstance(f,str) or f not in FORMATS for f in formats):raise ScoreError('Invalid export formats')
    expected_count=math.ceil(end*fps-1e-10)-math.ceil(start*fps-1e-10)
    if expected_count!=len(poses) or abs(m['encoded_duration']-len(poses)/fps)>1e-9 or m['first_score_time']!=poses[0]['time'] or m['last_score_time']!=poses[-1]['time']:
        raise ScoreError('Export timing metadata differs from poses')
    for p in poses:
        if abs(p['time']-p['frame']/fps)>1e-9 or not start-1e-9<=p['time']<end:raise ScoreError('Pose lies outside saved frame grid')
    for fmt,file in (('sheet','contact-sheet.png'),('gif','animation.gif'),('mp4','animation.mp4')):
        if fmt in formats and file not in files:raise ScoreError(f'Missing {fmt} artifact')
    if 'svg' in formats:
        if settings['loose_svg']:
            if len([n for n in files if n.startswith('svg/')])!=len(poses):raise ScoreError('SVG frame count mismatch')
        elif not {'svg-frames.zip','representative.svg'}<=set(files):raise ScoreError('Missing SVG archive')
    if 'png' in formats and len([n for n in files if n.startswith('png/')])!=len(poses):raise ScoreError('PNG frame count mismatch')
    report=_strict_read(path/'audit.json')
    if not isinstance(report,dict) or not isinstance(report.get('passed'),bool):raise ScoreError('Invalid saved audit report')
    if not isinstance(m.get('audit_passed'),bool) or m['audit_passed']!=report['passed']:raise ScoreError('Saved audit summary differs from manifest')
    return m,hashlib.sha256(manifest_path.read_bytes()).hexdigest()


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
    existing_token=None
    if out.is_symlink():raise ScoreError("Refusing export destination symlink")
    if out.exists():
        _,existing_token=verify_existing_export(out)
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
        if out.exists() or out.is_symlink():
            if existing_token is None:raise ScoreError("Destination appeared during rendering; no files replaced")
            _,current_token=verify_existing_export(out)
            if current_token!=existing_token:raise ScoreError("Destination changed during rendering; no files replaced")
            # Only the validated, unchanged generated inventory may be replaced.
            backup=Path(temp)/"previous"; out.rename(backup)
        elif existing_token is not None:
            raise ScoreError("Destination disappeared during rendering; refusing replacement")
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
    manifest,_=verify_existing_export(path)
    return load(path/"recipe.json"),manifest["settings"]
