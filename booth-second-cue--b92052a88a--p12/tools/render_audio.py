"""Print the actual audience sound from a recorded show, one 500-sample tick at a time."""
import argparse, json, pathlib, subprocess, wave
ROOT=pathlib.Path(__file__).resolve().parents[1]
def render(record, target, start=0, stop=None):
    data=json.loads(subprocess.check_output(['node',str(ROOT/'tools/trace.js'),str(record)]))
    track=ROOT/'assets'/(data['film']+'.wav')
    lengths={'ferry':[196,184,92],'mail':[182,204,99],'glass':[208,185,108]}[data['film']]
    with wave.open(str(track),'rb') as src, wave.open(str(target),'wb') as out:
        out.setparams(src.getparams())
        for row in data['rows'][start:stop]:
            if row['valid']:
                src.setpos(500*(sum(lengths[:row['reel']])+row['pos']))
                samples=src.readframes(500)
            else:
                samples=bytes(1000)
            out.writeframesraw(samples)
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('record',type=pathlib.Path);arg.add_argument('out',type=pathlib.Path)
    arg.add_argument('--start',type=int,default=0);arg.add_argument('--stop',type=int)
    args=arg.parse_args();render(args.record,args.out,args.start,args.stop)
