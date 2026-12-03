"""Inspect isolated written attacks in the encoded mix, with no synthesizer calls."""
import csv
import json
from collections import Counter
import numpy as np
from scipy.signal import periodogram
from score import ROOT
from verify import read_wav

def profile():
    with (ROOT/'evidence/events.csv').open() as f:
        items=list(csv.DictReader(f))
    pcm=read_wav(ROOT/'audio/01-one-length.wav').astype(float)
    frames=Counter(int(i['frame']) for i in items)
    data=[]
    for item in items:
        frame=int(item['frame'])
        if frames[frame]!=1 or item['stroke']=='!':
            continue
        signal=pcm[frame:frame+1920].mean(axis=1)
        hz,power=periodogram(signal,fs=24000)
        centroid=np.sum(power*hz)/np.sum(power)
        data.append([int(item['lane']),int(item['bar']),frame,round(float(centroid),1)])
    with (ROOT/'evidence/isolated-timbres.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['lane','bar','frame','spectral_centroid_hz_first_80ms'])
        w.writerows(data)
    bands=[np.median([r[-1] for r in data if r[0]==n]) for n in range(3)]
    assert bands[0]>bands[1]>bands[2]
    print(json.dumps({'isolated_events':len(data),'median_centroid_hz_by_lane':bands}))
if __name__=='__main__':
    profile()
