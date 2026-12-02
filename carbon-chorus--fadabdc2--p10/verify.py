"""Exercise the public renderer, fully decode the release movie and compare re-editions."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from render import decode_still, ffmpeg, run
from exhibit import measure_audio, final_mark_metrics

ROOT=Path(__file__).resolve().parent
EDITION=ROOT/"evidence/edition"


def require(condition,message):
    if not condition:
        raise AssertionError(message)


def probe(movie):
    result=run("ffprobe","-v","error","-count_frames","-show_streams","-of","json",movie,
               stdout=subprocess.PIPE)
    return {s["codec_type"]:s for s in json.loads(result.stdout)["streams"]}


def pcm(movie):
    result=ffmpeg("-i",movie,"-map","0:a:0","-ac","1","-ar","24000","-f","f32le","pipe:1",
                  stdout=subprocess.PIPE)
    return np.frombuffer(result.stdout,dtype="<f4")


def render_again(out,seed,width,fps):
    run(sys.executable,"-B",ROOT/"render.py","--out",out,"--seed",seed,"--width",width,"--fps",fps)
    return json.loads((out/"edition.json").read_text())


def verify():
    movie=EDITION/"carbon-chorus.mp4"
    manifest=json.loads((EDITION/"edition.json").read_text())
    require(hashlib.sha256(movie.read_bytes()).hexdigest()==manifest["movie_sha256"],"movie checksum")
    streams=probe(movie)
    v,a=streams["video"],streams["audio"]
    require((v["codec_name"],v["pix_fmt"],v["width"],v["height"],v["avg_frame_rate"],int(v["nb_read_frames"]))==
            ("h264","yuv420p",768,432,"24/1",528),"video format/count")
    require((a["codec_name"],a["channels"],a["sample_rate"])==("aac",1,"24000"),"audio format")
    require(abs(float(v["duration"])-22)<.001 and abs(float(a["duration"])-22)<.001,"stream duration")
    stills={}
    for name,s in manifest["stills"].items():
        frame=decode_still(movie,s["frame"])
        with Image.open(EDITION/"stills"/f"{name}.png") as published:
            require(frame.tobytes()==published.convert("RGB").tobytes(),f"decoded still {name}")
        require(hashlib.sha256(frame.tobytes()).hexdigest()==s["decoded_sha256"],f"decoded hash {name}")
        stills[name]=np.asarray(frame,dtype=float).mean(axis=2)
    coverage={n:round(float((im<180).mean()),6) for n,im in stills.items()}
    require(.001<coverage["call"]<.01 and coverage["assembly"]>8*coverage["call"],"call/assembly")
    require(coverage["compression"]>2*coverage["assembly"] and
            coverage["reply"]<coverage["erasure"]<.6*coverage["compression"],"knot and erasure")
    require(float((stills["reply"]<210).mean())>.07,"memory must survive the erasure")
    before_reply=np.asarray(decode_still(movie,466),dtype=float).mean(axis=2)
    reply_delta=before_reply-stills["reply"]
    fresh_reply=float((reply_delta[235:355,60:290]>25).mean())
    require(fresh_reply>.006, "last pencil must deposit a fresh mark")
    audio=pcm(movie)
    def rms(start,end):
        samples=audio[round(start*24000):round(end*24000)]
        return round(float(np.sqrt(np.mean(samples*samples))),6)
    levels={name:rms(t0,t1) for name,t0,t1 in [("call",1,3),("assembly",6,9),("compression",11,14),
                                                ("rub",16.9,18.5),("rest",19.40,19.50),("reply",20.1,21.1)]}
    require(all(levels[k]>.015 for k in ("call","assembly","compression","rub","reply")),"active audio")
    require(levels["rest"]<.005 and levels["compression"]>levels["call"],"dynamic contour")
    require(np.max(np.abs(audio))<.99,"audio headroom")
    phone=final_mark_metrics(movie,320)
    require(phone["changed_pixels"]>60 and phone["fraction_changed_on_clear_paper"]>.9,"isolated reply at phone scale")
    signature=measure_audio(movie)
    require(all(event["local_spectral_prominence_db"]>6 for event in signature),"six resonant accents on the soundtrack")
    # Decode every frame at low resolution to inspect temporal differences independently of the score.
    result=ffmpeg("-i",movie,"-an","-vf","scale=128:72","-pix_fmt","gray","-threads","1","-f","rawvideo",
                  "pipe:1",stdout=subprocess.PIPE)
    frames=np.frombuffer(result.stdout,dtype=np.uint8).reshape(-1,72,128).astype(float)
    require(len(frames)==528,"full decode length")
    changes=np.abs(np.diff(frames,axis=0))
    for lo,hi in [(1,3),(5,9),(10,15),(17,18.5),(20,21.3)]:
        window=changes[round(24*lo):round(24*hi)]
        require(window.max()>10 and (window>3).sum(axis=(1,2)).max()>=3,f"local motion at {lo}")
    with TemporaryDirectory(prefix="carbon-verify-") as tmp:
        work=Path(tmp)
        repeat=render_again(work/"repeat",619,768,24)
        for name,s in manifest["stills"].items():
            require(repeat["stills"][name]["raw_sha256"]==s["raw_sha256"],f"same-seed source at {name}")
            require(repeat["stills"][name]["decoded_sha256"]==s["decoded_sha256"],f"same-seed encode at {name}")
        require(np.array_equal(pcm(work/"repeat/carbon-chorus.mp4"),audio),"same-seed audio")
        def video_digest(path):
            return ffmpeg("-i",path,"-an","-vcodec","rawvideo","-threads","1","-f","hash","-hash","sha256","pipe:1",stdout=subprocess.PIPE).stdout.strip()
        digest=video_digest(movie)
        require(video_digest(work/"repeat/carbon-chorus.mp4")==digest,"full decoded video reproduction")
        # Match dimensions and times so colour and shape differences cannot come from resizing.
        variant=render_again(work/"other",620,768,24)
        alt=np.asarray(Image.open(work/"other/stills/compression.png"),dtype=float).mean(axis=2)<180
        primary=stills["compression"]<180
        mask_iou=float(np.logical_and(alt,primary).sum()/np.logical_or(alt,primary).sum())
        require(.05<mask_iou<.9, "different seed should alter the knot while retaining a shared score")
        require(variant["stills"]["compression"]["raw_sha256"]!=repeat["stills"]["compression"]["raw_sha256"],
                "different-seed source")
        width_check=subprocess.run([sys.executable,"-B",str(ROOT/"render.py"),"--width","161"],capture_output=True)
        require(width_check.returncode==2,"invalid dimensions")
    return {"video":{"codec":v["codec_name"],"frames_decoded":int(v["nb_read_frames"]),"dimensions":[v["width"],v["height"]],
                    "duration":float(v["duration"])},"audio_rms":levels,"peak":round(float(np.max(np.abs(audio))),5),
            "dark_fraction":coverage,"fresh_reply_patch_fraction":round(fresh_reply,6),
            "seed619_vs_620_dark_mask_intersection_over_union":round(mask_iou,5),
            "phone_320":phone,"signature_resonances":signature,
            "same_seed":"five source stills, all 528 decoded frames and entire decoded soundtrack matched",
            "decoded_video_sha256":digest.decode().split("=")[-1],
            "criteria":"all passed"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,help="also save the observations as JSON")
    args=p.parse_args()
    result=json.dumps(verify(),indent=2)+"\n"
    if args.report: args.report.write_text(result)
    print(result,end="")
