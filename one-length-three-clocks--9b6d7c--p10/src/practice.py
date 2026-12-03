"""Write a sampling-aligned rehearsal take with optional partner substitution."""
import argparse
import wave
from pathlib import Path
import numpy as np
from render import mix_score
from score import RATE, SLUGS

# [Inclusive start, exclusive end] in seconds and original entry pulse.
PASSAGES = {'lend':(36,48,.75), 'return':(84,96,.50),
            'reentry':(24,42,.75), 'whole':(0,120,.75)}

def count_bar(period):
    """Four taps in the tempo at the beginning of the selected passage."""
    track = np.zeros((round(4*period*RATE),2),dtype='<i2')
    t = np.arange(round(.05*RATE))/RATE
    for beat in range(4):
        tone = 1340 if beat==0 else 950
        index = round(beat*period*RATE)
        tap = 6600*np.sin(2*np.pi*tone*t)*np.exp(-t/.012)
        track[index:index+len(t)] = np.rint(tap[:,None])
    return track

def rehearsal(output, part, passage, mode, repeats=2, count_in=True):
    start, end, pulse = PASSAGES[passage]
    master, solo, _ = mix_score(SLUGS.index(part), (start,end))
    ensemble = master[start*RATE:end*RATE]
    difference = ensemble.astype(np.int32)-solo
    if np.abs(difference).max() > 32767:
        raise ValueError('Rehearsal mix exceeds PCM range')
    without = difference.astype('<i2')
    prelude = count_bar(pulse) if count_in else np.empty((0,2), dtype='<i2')
    # Stream repeats to disk so full-piece practice uses constant memory.
    with wave.open(str(output),'wb') as f:
        f.setparams((2,2,RATE,0,'NONE','raw'))
        for turn in range(repeats):
            f.writeframes(prelude.tobytes())
            performance = {'solo':solo, 'minus':without, 'all':ensemble,
                           'exchange':ensemble if turn%2==0 else without}[mode]
            f.writeframes(performance.tobytes())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--part',required=True,choices=SLUGS)
    parser.add_argument('--passage',required=True,choices=PASSAGES)
    parser.add_argument('--mode',required=True,choices=['solo','minus','all','exchange'])
    parser.add_argument('--repeat',type=int,choices=range(1,9),default=2,metavar='1..8')
    parser.add_argument('--no-count',action='store_true',help='Join consecutive takes directly, without a count-in.')
    parser.add_argument('--output',type=Path,required=True,help='Destination .wav file')
    args=parser.parse_args()
    if args.output.suffix.lower()!='.wav':
        parser.error('output requires a .wav extension')
    if args.mode=='exchange' and args.repeat<2:
        parser.error('exchange needs at least two takes')
    rehearsal(args.output,args.part,args.passage,args.mode,args.repeat,not args.no_count)

if __name__=='__main__':
    main()
