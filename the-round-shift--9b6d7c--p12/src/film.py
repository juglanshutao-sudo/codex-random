"""Render the artwork to H.264 with a small original Foley soundtrack."""
import argparse, math, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from raster import Pixels
from motion import W,H,FPS,SCORE,ROOT,angle,camera,shot_at,validate
from drawing import picture


def frame(t):
    shot=shot_at(t)
    xml=picture(shot,t,camera(shot,t),angle(t))
    return Pixels(xml,W,H)


def foley(output):
    sr=24000
    t=np.arange(int(sr*SCORE['duration']))/sr
    rng=np.random.default_rng(73)
    noise=rng.normal(0,1,len(t))
    slow=np.convolve(noise,np.ones(100)/100,mode='same')
    def window(a,b):
        return np.clip((t-a)/.75,0,1)*np.clip((b-t)/.75,0,1)
    wash=window(-1,12.4)*(.118*np.sin(2*math.pi*(54*t+.5*np.sin(3*t)))+slow*.12)*( .68+.32*np.cos(5*t))
    gate=window(11.8,25.4)*(.15*slow+.018*np.sin(2*math.pi*149*t))
    cook=window(24.8,38.5)*(.026*noise+.07*slow)*(.8+.2*np.sin(3*t))
    bus=window(37.8,57)*(.105*np.sin(2*math.pi*(45*t+2*np.sin(t*.42)))+.18*slow)
    sig=wash+gate+cook+bus+.045*slow
    for start,freq,level,decay in [(3.8,550,.16,12),(7.2,230,.15,9),(12,430,.17,7),(17.3,690,.14,9),(19.9,810,.11,8),(25,425,.19,5),(28.7,590,.16,7),(30,980,.13,9),(32.4,670,.16,7),(38,190,.24,7),(42.8,660,.14,4),(43.25,825,.15,4),(49.8,495,.11,2),(50.4,660,.08,2),(51.8,825,.07,1.3)]:
        start_i=int(start*sr); u=np.arange(min(sr*2,len(sig)-start_i))/sr
        env=(1-np.exp(-u*120))*np.exp(-decay*u)
        sig[start_i:start_i+len(u)]+=level*env*(np.sin(2*np.pi*freq*u)+.25*np.sin(2*np.pi*freq*2.63*u))
    sig*=np.clip(t/.6,0,1)*np.clip((SCORE['duration']-t)/2,0,1)
    with wave.open(str(output),'wb') as out:
        out.setparams((1,2,sr,0,'NONE',''));out.writeframes((sig*32767).astype('<i2').tobytes())


def render(out):
    with tempfile.TemporaryDirectory() as tmp:
        audio=Path(tmp)/'sound.wav'; foley(audio)
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(audio),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-movflags','+faststart',str(out)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
            for f in range(SCORE['duration']*FPS):
                surface=frame(f/FPS)
                enc.stdin.write(surface.get_data())
            enc.stdin.close()
            if enc.wait():raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--still',type=float)
    cli.add_argument('--output',type=Path)
    opt=cli.parse_args()
    validate()
    if opt.still is not None:
        if not (0<=opt.still<SCORE['duration']):cli.error('still time falls outside film')
        frame(opt.still).write_to_png(str(opt.output or ROOT/'output/still.png'))
    else:render(opt.output or ROOT/'output/the-round-shift-v2.mp4')
