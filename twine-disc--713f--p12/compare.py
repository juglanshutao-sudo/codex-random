"""Reproduce shutter versus spin comparisons on the emitted sailboat textures."""
import argparse
import json
import math
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageDraw

import atelier as lab

CASES=[(8,0),(8,31.25),(8,125),(4,250)]
PHASES=24
SAMPLES=96
SIZE=224


def analyse(out, art):
    out.mkdir(parents=True,exist_ok=True)
    sample = lab.SCENES[1]
    phases = np.arange(PHASES)*math.tau/PHASES
    with tempfile.TemporaryDirectory() as tmp:
        faces=[lab.disc(lab.raster(art/f"02-{side}.svg",Path(tmp)/f"{side}.png",448),SIZE)
               for side in "ab"]
    sheet=Image.new("RGB",(1136,879),lab.PALE)
    d=ImageDraw.Draw(sheet)
    lab.label(d,28,24,"一圈光进来以后",35,lab.DARK,"serif")
    lab.label(d,28,75,"渡信  /  曝光试样",18,lab.RED,"bold")
    lab.label(d,270,76,"原始曝光局部     ·     同一纸盘    ·    相位从左至右",18,lab.DARK)
    xs=[233,459,685,911]
    for x,deg in zip(xs,[0,90,180,270]):
        lab.label(d,x,120,f"{deg}°",19,lab.RED,"italic")
    d.line((28,150,1108,150),fill=lab.TEAL,width=1)
    report=[]
    equivalent=None
    for row,(rate,shutter) in enumerate(CASES):
        frames=[lab.exposure(faces,p,rate,shutter,SAMPLES,lab.PALE) for p in phases]
        # Fixed interior rectangle includes both mainsail and hull. Units are sRGB code values.
        crops=[im.crop((46,64,184,160)) for im in frames]
        stack=np.array(crops,dtype=np.float32)
        phase_rms=float(np.sqrt(np.mean(stack.std(axis=0)**2)))
        front_weights=[sum(math.cos(p+(j+.5-SAMPLES/2)*math.tau*rate*shutter/
                               (1000*SAMPLES))>=0 for j in range(SAMPLES))/SAMPLES for p in phases]
        item=dict(hz=rate,exposure_ms=shutter,turns=rate*shutter/1000,
                  phase_rms_srgb=round(phase_rms,6),
                  front_fraction_min=round(min(front_weights),6),front_fraction_max=round(max(front_weights),6))
        if row==2:
            equivalent=stack.copy()
        if row==3:
            diff=int(np.abs(equivalent-stack).max())
            item["max_delta_vs_8hz_125ms"]=diff
            assert diff==0
        report.append(item)
        y=170+row*151
        lab.label(d,28,y+10,f"{shutter:g} ms",25,lab.DARK,"bold")
        lab.label(d,28,y+53,f"{rate} 转/秒  ·  {item['turns']:g} 圈",15,lab.DARK)
        lab.label(d,28,y+84,f"相位波动  {phase_rms:.2f}",15,lab.RED)
        for x,idx in zip(xs,[0,6,12,18]):
            crop=crops[idx].resize((180,125),Image.Resampling.LANCZOS)
            sheet.paste(crop,(x,y))
        d.line((28,y+136,1108,y+136),fill=lab.TEAL,width=1)
    lab.label(d,28,787,"相位波动",18,lab.DARK,"bold")
    lab.label(d,165,787,"固定局部跨 24 个相位的像素标准差，再求均方根。单位为 8 位 sRGB 级。",17,lab.DARK)
    lab.label(d,28,835,"相同开窗转角产生相同读数。连续光下，接近整圈的曝光同时保留上下压缩的痕迹。",18,lab.DARK,"serif")
    sheet.save(out/"shutter-study.png",optimize=True)
    data={"scene":sample["name"],"samples_per_window":SAMPLES,"phase_count":PHASES,
          "source_disc_px":SIZE,"roi_xyxy":[46,64,184,160],"rows":report}
    (out/"shutter-study.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    assert report[0]["phase_rms_srgb"]>report[1]["phase_rms_srgb"]>report[2]["phase_rms_srgb"]
    print(json.dumps(data,ensure_ascii=False,indent=2))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--art",type=Path,default=lab.ROOT/"art")
    ap.add_argument("--out",type=Path,default=lab.ROOT/"output")
    a=ap.parse_args()
    analyse(a.out,a.art)
