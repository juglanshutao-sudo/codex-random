"""Decode the real film and compare selected frames with a fresh seed replay."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

from film import SAMPLE_RATE, render
from rain import COUNT, FPS, H, SEED, W, Pane


def verify(path, seed):
    result=subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)])
    video,audio=json.loads(result)['streams']
    assert (video['width'],video['height'],int(video['nb_frames']))==(W,H,COUNT)
    assert video['r_frame_rate']==f'{FPS}/1' and video['pix_fmt']=='yuv420p'
    assert audio['channels']==2 and int(audio['sample_rate'])==SAMPLE_RATE
    print(f"{video['codec_name']} {W}x{H} {FPS} fps {COUNT} frames, {video['duration']} s")
    print(f"{audio['codec_name']} {SAMPLE_RATE} Hz stereo, {audio['duration']} s")
    cmd=['ffmpeg','-v','error','-i',str(path),'-map','0:v:0','-threads','1',
         '-f','rawvideo','-pix_fmt','rgb24','-']
    selected={0,18,64,71,72,95,156,173,174,189,241,251}
    p=Pane(seed)
    hashes=set()
    max_error=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as decoder:
        for frame in range(COUNT):
            decoded=decoder.stdout.read(W*H*3)
            assert len(decoded)==W*H*3
            hashes.add(hashlib.sha256(decoded).digest())
            p.step()
            if frame in selected:
                target=np.array(render(p)).astype('int16')
                actual=np.frombuffer(decoded,dtype=np.uint8).reshape((H,W,3))
                mae=float(np.abs(target-actual).mean())
                assert mae<7, (frame,mae)
                print(f'frame {frame:3d}, source vs decoded RGB MAE {mae:.3f}')
            max_error=max(max_error,abs(p.ledger()['error']))
        assert not decoder.stdout.read(1) and decoder.wait()==0
    assert len(hashes)==COUNT
    print(f'{len(hashes)} distinct decoded frames, max mass residual {max_error:.3g}')
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-f','f32le','-'])
    samples=np.frombuffer(pcm,dtype='<f4').reshape(-1,2)
    # AAC may append a final encoder block beyond the MP4 edit's duration.
    assert abs(len(samples)-COUNT/FPS*SAMPLE_RATE)<1024
    for lo,hi in ((0,3),(3,7.25),(7.25,10.5)):
        chunk=samples[round(lo*SAMPLE_RATE):round(hi*SAMPLE_RATE)]
        rms=np.sqrt(np.mean(chunk**2,axis=0))
        print(f'audio {lo:g}–{hi:g}s RMS L/R {rms[0]:.4f}/{rms[1]:.4f}')
        assert .001<min(rms) and np.max(np.abs(chunk))<1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',nargs='?',type=Path,default=Path('output/the-last-crossing.mp4'))
    parser.add_argument('--seed',type=int,default=SEED)
    args=parser.parse_args()
    verify(args.path,args.seed)
