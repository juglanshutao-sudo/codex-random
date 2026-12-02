"""Rebuild exhibition materials and comparison evidence from the three encoded cuts."""
import csv
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from render import decode_still, ffmpeg

ROOT = Path(__file__).resolve().parent
EXHIBIT = ROOT/"evidence/exhibition"
FILM = ROOT/"evidence/edition/carbon-chorus.mp4"
CUTS = {name: ROOT/f"evidence/revisions/{name}/carbon-chorus.mp4" for name in ("v1","v2")}
CUTS["v3"] = FILM
TIMES = [1.29,2.88,5.08,8.54,12.79,15.79,18.33,19.42,21.20]


def frames(movie,times,width):
    return [decode_still(movie,round(t*24)).resize((width,width*9//16),Image.Resampling.LANCZOS) for t in times]


def final_mark_metrics(movie,width):
    blank,before,after=frames(movie,[0,19.42,21.75],width)
    paper,rest,reply=(np.asarray(im,dtype=float).mean(axis=2) for im in (blank,before,after))
    delta=rest-reply
    changed=delta>12
    return {"changed_pixels":int(changed.sum()),"median_darkening":round(float(np.median(delta[changed])),2),
            "fraction_changed_on_clear_paper":round(float(np.mean((paper-rest)[changed]<8)),4)}


def decoded_audio(movie):
    data=ffmpeg("-i",movie,"-map","0:a:0","-ar","24000","-ac","1","-f","f32le","pipe:1",stdout=subprocess.PIPE)
    return np.frombuffer(data.stdout,dtype="<f4")[:22*24000]


def resonance_level(pcm,at,pitch):
    window=pcm[round((at+.005)*24000):round((at+.095)*24000)]
    spectrum=np.abs(np.fft.rfft(window*np.hanning(len(window)),n=8192))**2
    freq=np.fft.rfftfreq(8192,1/24000)
    center=np.abs(freq-pitch)<9
    shoulder=(np.abs(freq-pitch)>30)&(np.abs(freq-pitch)<78)
    return round(float(10*np.log10((spectrum[center].mean()+1e-10)/(spectrum[shoulder].mean()+1e-10))),2)


def measure_audio(movie):
    pcm=decoded_audio(movie)
    out=[]
    for hand,start,length,ratio in [("call",.18,2.4,1.),("reply",19.55,1.25,2/3)]:
        for phase,pitch in [(.17,440.),(.40,550.),(.79,330.)]:
            at=start+phase*length
            out.append({"hand":hand,"onset_seconds":round(at,5),"pitch_hz":round(pitch*ratio,2),
                        "local_spectral_prominence_db":resonance_level(pcm,at,pitch*ratio)})
    return out


def draw_poster():
    bg=(238,229,207)
    ink=(33,35,31)
    oxide=(144,57,36)
    poster=Image.new("RGB",(1080,1360),bg)
    d=ImageDraw.Draw(poster)
    font_dir=Path("/usr/share/fonts/truetype/dejavu")
    def font(name,px):
        return ImageFont.truetype(str(font_dir/f"DejaVu{name}.ttf"),px)
    title=font("Serif",134)
    roman=font("Serif",34)
    meta=font("Sans",23)
    mono=font("SansMono",17)
    d.line((65,64,1015,64),fill=ink,width=2)
    d.text((65,87),"A GENERATIVE FILM",font=mono,fill=ink)
    d.text((1015,87),"EDITION 619  /  2026",font=mono,fill=ink,anchor="ra")
    d.text((54,117),"Carbon",font=title,fill=ink)
    d.text((308,238),"Chorus",font=title,fill=oxide)
    # Picture is an enlargement of the decoded frame, with its entire marked area intact.
    focus=decode_still(FILM,372).crop((31,47,734,378))
    focus=focus.resize((1000,471),Image.Resampling.LANCZOS)
    poster.paste(focus,(40,444))
    d.line((65,977,1015,977),fill=ink,width=2)
    d.text((65,1006),"Forty pencils gather around one bend.",font=roman,fill=ink)
    d.text((65,1055),"One hand brings it back.",font=roman,fill=ink)
    d.text((65,1218),"Original moving image and sound",font=meta,fill=ink)
    d.line((65,1275,1015,1275),fill=ink,width=1)
    d.text((65,1300),"22 SECONDS  /  COLOUR  /  MONO",font=mono,fill=ink)
    d.text((1015,1300),"CARBON CHORUS",font=mono,fill=oxide,anchor="ra")
    poster.save(EXHIBIT/"exhibition-poster.jpg",quality=93)


def main():
    EXHIBIT.mkdir(parents=True,exist_ok=True)
    gallery=Image.new("RGB",(960,540))
    for k,im in enumerate(frames(FILM,TIMES,320)):
        gallery.paste(im,(k%3*320,k//3*180))
    gallery.save(EXHIBIT/"sequence-320.png")
    comparison=Image.new("RGB",(960,3*204),(238,229,207))
    label=ImageDraw.Draw(comparison)
    report={}
    for row,(name,movie) in enumerate(CUTS.items()):
        for i,(t,frame) in enumerate(zip([3,19.42,21.75],frames(movie,[3,19.42,21.75],320))):
            comparison.paste(frame,(i*320,row*204))
            label.text((i*320+14,row*204+183),f"{name.upper()}    {t:.2f} s",fill=(50,48,43))
        report[name]={"phone_pixels":{str(w):final_mark_metrics(movie,w) for w in (160,320)},
                      "resonance":measure_audio(movie)}
    comparison.save(EXHIBIT/"cut-comparison.jpg",quality=94)
    with (EXHIBIT/"decoded-audio-levels.csv").open("w",newline="") as f:
        out=csv.writer(f)
        out.writerow(["start_seconds","end_seconds","rms","peak_absolute"])
        samples=decoded_audio(FILM)
        for k in range(0,len(samples),240):
            data=samples[k:k+240]
            out.writerow([f"{k/24000:.2f}",f"{(k+len(data))/24000:.2f}",f"{np.sqrt(np.mean(data*data)):.7f}",f"{np.abs(data).max():.7f}"])
    (EXHIBIT/"cut-measurements.json").write_text(json.dumps(report,indent=2)+"\n")
    draw_poster()
    print("Wrote five exhibition files and measurement tables to", EXHIBIT)


if __name__=="__main__":
    main()
