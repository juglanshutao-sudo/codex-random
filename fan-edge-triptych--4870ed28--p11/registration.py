"""Displace both score lines across the actual PDF inks, keeping their separation fixed."""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat
from edition import project, read_edition
from proof import font

FACES=(('recto',1),('edge',0),('verso',-1))


def misregister(spec,strips,error,alternating=False):
    # Positive error moves the extraction window toward verso. Outside the
    # original three printed bands this portion of the leaf is unprinted.
    total_mm=2*spec['band_mm']+spec['stock_mm']
    displaced=[]
    for index,strip in enumerate(strips):
        sign=-1 if alternating and index%2 else 1
        dy=sign*error*strip.height/total_mm
        displaced.append(strip.transform(strip.size,Image.Transform.AFFINE,
                         (1,0,0,0,1,dy),resample=Image.Resampling.NEAREST,
                         fillcolor=(255,255,255)))
    return displaced


def assess(directory,out):
    out.mkdir(parents=True,exist_ok=True)
    spec,strips=read_edition(directory)
    ideal={name:project(spec,strips,fan) for name,fan in FACES}
    snapshots={}
    records=[]
    for mode,values in [('systematic',(-1.,-.8,-.4,-.2,-.1,0.,.1,.2,.4,.8,1.)),
                        ('alternating',(.1,.2,.4,.8,1.))]:
        for error in values:
            data=misregister(spec,strips,error,mode=='alternating')
            for name,fan in FACES:
                result=project(spec,data,fan)
                diff=ImageChops.difference(ideal[name],result)
                mae=sum(ImageStat.Stat(diff).mean)/3
                if error==0:
                    assert diff.getbbox() is None
                if (mode,error) in [('systematic',0.),('alternating',.2),('systematic',.8),('systematic',-.8)]:
                    snapshots[(mode,error,name)]=result
                width=spec['stock_mm'] if name=='edge' else spec['band_mm']
                records.append((mode,error,name,round(min(1.,abs(error)/width),4),round(mae,3)))
    with (out/'registration.csv').open('w',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(('pattern','offset_mm','scene','geometric_fraction_outside_own_ink','rgb_mae_0_to_255'))
        writer.writerows(records)
    labels=[('systematic',0.,'Correct fold'),('alternating',.2,'Alternate +/-0.20 mm'),
            ('systematic',.8,'All +0.80 mm'),('systematic',-.8,'All -0.80 mm')]
    plate=Image.new('RGB',(1190,734),'#f2ede1')
    draw=ImageDraw.Draw(plate)
    draw.text((30,20),'FOLD REGISTRATION   /   DIGITAL PRESS PROOF',fill='#93432c',font=font(17))
    draw.text((28,49),'What gets caught in the fold?',fill='#203e3d',font=font(39,True))
    draw.text((30,109),'Recovered from the print PDF. White is the unprinted leaf beyond the three bands.',fill='#203e3d',font=font(16))
    for row,(mode,error,label) in enumerate(labels):
        top=151+row*139
        draw.text((31,top),label,fill='#203e3d',font=font(20,True))
        for j,(name,fan) in enumerate(FACES):
            im=snapshots[(mode,error,name)]
            x=30+j*383
            height=round((im.height/im.width)*365)
            plate.paste(im.resize((365,height),Image.Resampling.LANCZOS),(x,top+30))
    draw.text((30,710),'RECTO   /   mudflats',fill='#203e3d',font=font(14))
    draw.text((413,710),'EDGE   /   crossing',fill='#203e3d',font=font(14))
    draw.text((796,710),'VERSO   /   night signal',fill='#203e3d',font=font(14))
    plate.save(out/'registration.png')
    return records


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--edition',type=Path,default=Path(__file__).resolve().parent/'edition')
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'evidence')
    args=parser.parse_args()
    rows=assess(args.edition,args.out)
    print(f'{len(rows)} camera cases saved to {args.out}')
