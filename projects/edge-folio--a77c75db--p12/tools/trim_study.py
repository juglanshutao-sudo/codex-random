"""Measure uniform trim offset against the bundled physical PNG print strips."""
import base64
import csv
import io
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageStat
from read_print import Sheets, reconstruct


def experiment(print_file):
    data=Path(print_file).read_text()
    doc=Sheets()
    doc.feed(data)
    refs=reconstruct(data)
    n=int(doc.root["data-count"])
    band=round(float(doc.root["data-pitch"])*8)
    rows=[]
    for delta in [-4,-2,0,2,4,6,8]:
        for side in ["front","back"]:
            result=Image.new("RGB",(992,n*band),"white")
            missing_rows=0
            for sheet in doc.pages:
                for item in sheet:
                    if item["data-side"]!=side:
                        continue
                    leaf=int(item["data-leaf"])-1
                    payload=base64.b64decode(item["href"].split(",")[1])
                    with Image.open(io.BytesIO(payload)) as img:
                        # Orient each physical strip into the viewing plane, retaining bleed.
                        direction=Image.Transpose.TRANSPOSE if side=="front" else Image.Transpose.ROTATE_90
                        strip=img.convert("RGB").transpose(direction)
                    row=leaf if side=="front" else n-leaf-1
                    start=max(0,delta)
                    end=min(band+6,band+delta)
                    if end>start:
                        result.paste(strip.crop((0,start,992,end)),(0,row*band+start-delta))
                    missing_rows+=band-max(0,end-start)
            diff=ImageChops.difference(refs[side],result)
            mask=diff.getchannel("R")
            for channel in "GB":
                mask=ImageChops.lighter(mask,diff.getchannel(channel))
            total=992*n*band
            changed=total-mask.histogram()[0]
            rows.append([delta/8,side,changed,total,round(sum(ImageStat.Stat(diff).mean)/3,3),
                         round(missing_rows/(n*band),3)])
    assert all(row[2]==0 for row in rows if row[0]==0)
    assert all(row[5]==0 for row in rows if 0<=row[0]<=.75)
    assert all(row[5]>0 for row in rows if row[0]<0 or row[0]>.75)
    return rows


if __name__=="__main__":
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(["trim_outward_mm","side","changed_pixels","total_pixels","mean_abs_rgb_0_to_255","bare_fraction"])
    writer.writerows(experiment(sys.argv[1] if len(sys.argv)>1 else "examples/headland.print.html"))
