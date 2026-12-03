"""Check the shipped ALAC and its cue boundaries against the source performance."""
import argparse
import csv
import json
import subprocess
import os
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from playback import measure
from verify import amplitude, check, db, decode, info

FS=48000
ROOT=Path(__file__).resolve().parent

def check_edition(stems,release,evidence):
    edition=release/"five-listenings.m4a"
    cues=json.loads((evidence/"edit-cues.json").read_text())["cues"]
    notes=list(csv.DictReader((evidence/"notes.csv").open()))
    metadata=info(edition)
    out=decode(edition,0,2).astype(float)
    check(len(cues)==len(metadata["chapters"])==15,"Expected fifteen chapters")
    check(metadata["streams"][0]["codec_name"]=="alac" and len(out)==cues[-1]["edit_end"],
          "Unexpected ALAC codec or sample count")
    check(np.max(abs(out))<1,"ALAC clips")
    sources={k:wavfile.read(stems/(k+".wav"))[1].astype(float)/32767.
             for k in ("x","y","product","difference","master")}
    results=[]
    expected_order=("linear","product","low","mute","concert")
    for chapter in range(3):
        group=cues[5*chapter:5*chapter+5]
        phrase=group[0]["phrase"]
        rows=[n for n in notes if n["phrase"]==phrase]
        first,last=int(rows[0]["start_sample"]),int(rows[-1]["end_sample"])
        n=last-first
        # Select an interior held note, clear of fade-in and of previous-note echoes.
        selected=rows[2] if chapter==0 else rows[0]
        a=int(selected["start_sample"])-first+round(.24*FS)
        b=min(int(selected["end_sample"])-first-round(.15*FS),a+round(.56*FS))
        w=np.hanning(b-a)
        t=np.arange(b-a)/FS
        target=float(selected["difference_hz"])
        upper=float(selected["sum_hz"])
        delta=sources["difference"][first:last]
        # Independent reconstruction of the bus intervention.
        if chapter==0:
            control=np.interp(np.arange(first,last),[first,int(rows[1]["start_sample"]),
                                int(rows[2]["start_sample"])],[0,.5,1])
        else:
            control=1.25 if chapter==1 else 1.26
        solo=(.85*control*delta)[:,None]
        master=sources["master"][first:last]
        refs=(sources["x"][first:last]+sources["y"][first:last],sources["product"][first:last],
              delta,master-solo,master)
        levels={}
        decoded_clips={}
        for j,(cue,ref) in enumerate(zip(group,refs,strict=True)):
            lo,hi=cue["edit_start"],cue["edit_end"]
            meta=metadata["chapters"][chapter*5+j]
            check(cue["kind"]==expected_order[j] and (cue["source_start"],cue["source_end"])==(first,last),
                  "Cue source or order differs from score")
            check(meta["tags"]["title"]==cue["title"] and
                  abs(float(meta["start_time"])-lo/FS)<.0011,"Embedded chapter mismatch")
            next_index=chapter*5+j+1
            boundary=cues[next_index]["edit_start"] if next_index<len(cues) else hi
            check(abs(float(meta["end_time"])-boundary/FS)<.0011, "Embedded chapter end differs")
            clip=out[lo:hi]
            if ref.ndim==1:
                ref=np.column_stack((ref,ref))
            taper=np.ones(n)
            e=np.sin(np.linspace(0,np.pi/2,768))**2
            taper[:768],taper[-768:]=e,e[::-1]
            gold=ref*.56*taper[:,None]
            rmse=float(np.sqrt(np.mean((clip-gold)**2)))
            check(rmse<.000035,"Decoded audio differs from the expected intervention: "+cue["title"])
            window=clip[a:b].mean(axis=1)
            lev_delta=db(amplitude(window,target,t,w))
            lev_sum=db(amplitude(window,upper,t,w))
            levels[cue["kind"]]=[lev_delta,lev_sum]
            decoded_clips[cue["kind"]]=clip
            results.append({"chapter":chapter*5+j+1,"title":cue["title"],"window_start_s":round((lo+a)/FS,6),
                           "window_end_s":round((lo+b)/FS,6),"delta_hz":round(target,4),
                           "sum_hz":round(upper,4),"delta_dBFS":lev_delta,"sum_dBFS":lev_sum,
                           "whole_cut_rmse":round(rmse,8),"whole_cut_peak_dBFS":db(np.max(abs(clip)))})
        check(levels["product"][0]-levels["linear"][0]>48,"No physical difference-frequency contrast")
        check(abs(levels["product"][0]-levels["product"][1])<.6,"Product sidebands unequal")
        check(levels["low"][0]-levels["low"][1]>44,"Filtered low track contains strong sum")
        check(levels["concert"][0]-levels["mute"][0]>38,"Low bus failed to leave or return")
        check(np.sqrt(np.mean((decoded_clips["concert"][a:b]-decoded_clips["mute"][a:b]
                               -.56*solo[a:b])**2))<.003,"Cut/restore pair fails acoustic null")
    return out,{"file":edition.name,"codec":metadata["streams"][0]["codec_name"],
                "decoded_frames":len(out),"decoded_peak":round(float(np.max(abs(out))),7),
                "chapters":results}

def collect_output(edition, output):
    # The concat demuxer presents the original ALAC packets first. A separate
    # silent file gives the output device time to write the final source buffer.
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        (work/"performance.m4a").symlink_to(edition.resolve())
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i",
                        "anullsrc=r=48000:cl=stereo","-t","0.75","-c:a","alac",
                        "-sample_fmt","s16p",str(work/"drain.m4a")],check=True)
        playlist=work/"playlist.ffconcat"
        playlist.write_text("ffconcat version 1.0\nfile 'performance.m4a'\nfile 'drain.m4a'\n")
        subprocess.run(["ffplay","-nodisp","-nostats","-autoexit","-loglevel","error",
                        "-f","concat","-safe","0",str(playlist)],check=True,timeout=120,
                       env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(output),
                            "SDL_DISKAUDIODELAY":"4"})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stems",type=Path)
    parser.add_argument("--release",type=Path,default=ROOT/"release")
    parser.add_argument("--evidence",type=Path,default=ROOT/"evidence")
    parser.add_argument("--capture",type=Path,help="reuse an FFplay SDL disk stereo recording")
    args=parser.parse_args()
    decoded,report=check_edition(args.stems,args.release,args.evidence)
    with tempfile.TemporaryDirectory() as tmp:
        output=args.capture or Path(tmp)/"study.pcm"
        if args.capture is None:
            collect_output(args.release/"five-listenings.m4a",output)
        report["ffplay"]=measure(output,2,decoded)
        check(report["ffplay"]["matched_frames"]==len(decoded),"Player failed to drain the last frame")
        report["ffplay"]["method"]="FFplay concat: release packets followed by a separate 0.75 s silent tail"
    (args.evidence/"edit-audit.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    from edit_figure import draw
    draw(report["chapters"],args.evidence/"edit-spectrum.png")
    print("Fifteen ALAC cuts, five interventions per source phrase and full FFplay output verified.")

if __name__=="__main__":
    main()
