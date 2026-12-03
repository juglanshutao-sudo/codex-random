"""Make an unlabelled four-take coda from one cut under two masking spectra."""
import argparse, csv, json, random
from pathlib import Path
import numpy as np
from comparisons import read, write, edge_trim

ROOT=Path(__file__).resolve().parent
def power(x): return np.sqrt(np.mean(x.astype(float)**2))
def rms_band(x,sr,center=440,half=53):
    freqs=np.fft.rfftfreq(len(x),1/sr)
    energy=abs(np.fft.rfft(x*np.hanning(len(x))))**2
    return float(np.sum(energy[(freqs>=center-half)&(freqs<=center+half)]))
def make(folder, seed=61319):
    dry,sr=read(folder/'02-unbroken.wav')
    cut,_=read(folder/'03-silent-gaps.wav')
    mask,_=read(folder/'04-mask.wav')
    first,stop=round(1.60*sr),round(2.66*sr)
    start,end=round(2.12*sr)-first,round(2.30*sr)-first
    dry,cut,original=[x[first:stop].astype(np.int32) for x in (dry,cut,mask)]
    # Frequency-domain notch: a flat floor across 440 +/- 75 Hz and a cosine
    # shoulder to unity at +/- 145 Hz. Constrain filter tails to masker support.
    pad=sr//4
    freq=np.fft.rfftfreq(len(original)+2*pad,1/sr)
    distance=np.abs(freq-440)
    shape=np.sin(np.pi/2*np.clip((distance-75)/70,0,1))**2
    filtered=np.fft.irfft(np.fft.rfft(np.pad(original,(pad,pad)))*shape,
                          n=len(original)+2*pad)[pad:pad+len(original)]
    left,right=start-round(.024*sr),end+round(.024*sr)
    filtered[:left]=0; filtered[right:]=0
    edge=np.sin(np.linspace(0,np.pi/2,round(.006*sr)))**2
    filtered[left:left+len(edge)]*=edge
    filtered[right-len(edge):right]*=edge[::-1]
    filtered*=power(original[start:end])/power(filtered[start:end])
    notched=np.rint(filtered).astype(np.int32)
    kernels={'full-band':original,'notched':notched}
    targets={'cut':cut,'unbroken':dry}
    combinations=[(target,spectrum) for target in targets for spectrum in kernels]
    random.Random(seed).shuffle(combinations)
    # Each take repeats three times. The short silences are outside the clips.
    group_gap=np.zeros(round(.72*sr),dtype='<i2')
    loop_gap=np.zeros(round(.17*sr),dtype='<i2')
    reel=[]; key=[]; pos=0
    for i,(target,spectrum) in enumerate(combinations):
        if i: reel.append(group_gap);pos+=len(group_gap)
        x=targets[target]+kernels[spectrum]
        if max(abs(x))>=32760: raise ValueError('Run out of peak margin')
        clip=edge_trim(x,sr)
        group_start=pos
        for repeat in range(3):
            if repeat: reel.append(loop_gap);pos+=len(loop_gap)
            reel.append(clip);pos+=len(clip)
        key.append(dict(take='ABCD'[i],first_frame=group_start,stop_frame=pos,
                        seconds=round(group_start/sr,2),target=target,mask=spectrum))
    write(folder/'reverse-side.wav',np.concatenate(reel),sr)
    result={'order_seed':seed,'rate':sr,'source_frames':[first,stop],'gap_within_clip':[start,end],
            'clip_frames':len(dry),'repeats':3,'take_gap_frames':len(group_gap),'loop_gap_frames':len(loop_gap),
            'target_band_hz':[387,493],
            'notch_minus_full_band_rms_db':round(20*np.log10(power(notched[start:end])/power(original[start:end])),5),
            'notch_minus_full_target_band_db':round(10*np.log10(rms_band(notched[start:end],sr)/rms_band(original[start:end],sr)),2),
            'key':key}
    (folder/'reverse-key.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'release')
    p.add_argument('--seed',type=int,default=61319,help='Set the order of the four takes')
    args=p.parse_args()
    print(json.dumps(make(args.out,args.seed),indent=2))
