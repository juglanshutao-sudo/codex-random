"""Measure the two review observations from delivered V1/V2 frames at 320 px across."""
import json
import numpy as np
from PIL import Image,ImageDraw
from motion import ROOT
from verify import sample,MOVIE,measure,REGIONS

def run():
    indices=[600,604,608,1332]
    movies=[ROOT/'output/the-round-shift.mp4',MOVIE]
    gallery=Image.new('RGB',(720,540),'#1f2934');draw=ImageDraw.Draw(gallery)
    records=[]
    for version,movie in enumerate(movies):
        frames=sample(movie,indices)
        for i,f in enumerate(indices[:3]):
            src=Image.fromarray(frames[f])
            small=src.resize((320,180),Image.Resampling.LANCZOS)
            raw=np.asarray(small).astype(float)
            (cx,cy,r,_),_,_=measure(frames[f],REGIONS[1]);yy,xx=np.mgrid[:180,:320]
            rr=np.hypot(xx-cx/3,yy-cy/3)/(r/3)
            annulus=(rr>.38)&(rr<.79)
            luma=raw@np.array([.2126,.7152,.0722])
            # Deepest relief inside the lid, excluding handle, outer ink and marker.
            low=int(((luma<120)&annulus).sum())
            records.append(dict(version=version+1,frame=f,annulus_px=int(annulus.sum()),dark_relief_px=low))
            crop=small.crop((int(cx/3)-51,int(cy/3)-51,int(cx/3)+51,int(cy/3)+51))
            gallery.paste(crop.resize((102,102)),(version*360+12+i*115,40))
        small=Image.fromarray(frames[1332]).resize((320,180),Image.Resampling.LANCZOS)
        gallery.paste(small,(version*360+15,172))
        driver=small.crop((294,102,311,114))
        gallery.paste(driver.resize((136,96),Image.Resampling.NEAREST),(version*360+15,386))
        pixels=np.asarray(driver).astype(float)
        dark=int(((pixels@np.array([.2126,.7152,.0722]))<94).sum())
        warm=int(((pixels[:,:,0]-pixels[:,:,2]>39)&(pixels[:,:,0]>130)&(pixels[:,:,1]<170)).sum())
        records.append(dict(version=version+1,frame=1332,cab_roi_320=[294,102,311,114],
                            dark_silhouette_px=dark,warm_driver_px=warm))
        draw.text((version*360+14,13),f'V{version+1}  |  320 x 180 decoded picture',fill='#f3e2bb')
        draw.text((version*360+14,149),'Lid: F0600 / F0604 / F0608 at device scale',fill='#c4cebd')
        draw.text((version*360+14,358),'Street: same source time 55.500 s',fill='#c4cebd')
        draw.text((version*360+14,496),'Cab pixels  |  8x nearest-neighbour for inspection',fill='#c4cebd')
    out=ROOT/'evidence/v2'
    (out/'before-after.json').write_text(json.dumps(records,indent=2)+'\n')
    gallery.save(out/'before-after.png')
    for a,b in zip(records[:3],records[4:7]):
        assert b['dark_relief_px']>a['dark_relief_px']+25,(a,b)
    assert records[-1]['warm_driver_px']>records[3]['warm_driver_px']+10
    print(json.dumps(records,ensure_ascii=False))
if __name__=='__main__':run()
