"""Separate source-edge blur from dot-placement residual on the measured oblique edge."""
import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter


def compare_edges(archive, dest):
    out=[]
    with np.load(archive) as data:
        target=data['src_edge']/255.; y,x=np.indices(target.shape)
        distance=(x-46-.47*y)/np.hypot(1,.47)
        smooth=gaussian_filter(target,2.,radius=8,mode='reflect')
        for height in (8,16,31,64):
            for phase in (0,7):
                seams=np.array([s for s in range(phase or height,len(target),height) if 8<=s<len(target)-8])
                rows=np.isin(y,(seams[:,None]+np.arange(4)).ravel())
                mask=rows & (x>=8) & (x<target.shape[1]-8)
                for mode in ('carry','reset'):
                    dots=np.unpackbits(data[f'edge_{height}_{phase}_{mode}'],axis=1,count=target.shape[1])
                    result=gaussian_filter(dots.astype(float),2.,radius=8,mode='reflect')
                    for region, selected in [('all',mask),('near',mask & (abs(distance)<=3)),
                                             ('far',mask & (abs(distance)>8))]:
                        high=result[selected]-target[selected]; low=result[selected]-smooth[selected]
                        source_blur=smooth[selected]-target[selected]
                        out.append(dict(strip=height,phase=phase,mode=mode,region=region,pixels=int(selected.sum()),
                                        sharp_target_rmse=float(np.sqrt(np.mean(high**2))),
                                        filtered_target_rmse=float(np.sqrt(np.mean(low**2))),
                                        source_blur_rmse=float(np.sqrt(np.mean(source_blur**2))),
                                        cross_mean=float(np.mean(low*source_blur))))
    with dest.open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=out[0]);wr.writeheader();wr.writerows(out)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('csv',type=Path)
    args=p.parse_args();compare_edges(args.archive,args.csv)
