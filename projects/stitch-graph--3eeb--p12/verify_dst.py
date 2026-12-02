"""Read a compiled machine job with an independent library (pyembroidery)."""
from pathlib import Path
import argparse
import json
import math
from pyembroidery import EmbPattern,STITCH,JUMP,COLOR_CHANGE,END,COMMAND_MASK


def readback(directory):
    plan = json.loads((directory/'plan.json').read_text(encoding='utf-8'))
    pattern = EmbPattern.read_dst(str(directory/'pattern.dst'),{'trim_at':None,'clipping':False})
    read = [(round(x),round(y),cmd & COMMAND_MASK) for x,y,cmd in pattern.stitches]
    index = 0
    longest = 0.0
    last = (0,0)
    drops = jumps = 0
    for step in plan['commands']:
        op = step['op']
        if op=='LOAD':
            continue
        target = (round(step['x_mm']*10),round(step['y_mm']*10))
        if op=='JUMP':
            start=index
            while index<len(read) and read[index][2]==JUMP:
                pt=read[index][:2]
                assert max(abs(pt[i]-last[i]) for i in (0,1))<=121
                jumps+=1
                index+=1
                last=pt
            assert index>start and last==target
            continue
        want = {'ANCHOR':STITCH,'STITCH':STITCH,'COLOR':COLOR_CHANGE,'END':END}[op]
        assert read[index] == (*target,want), (index,step,read[index])
        if want==STITCH:
            longest=max(longest,math.dist(target,last)/10)
            drops+=1
        index+=1
        last=target
    assert len(read)==index
    assert longest <= plan['max_stitch_mm']
    return dict(records=len(read),drops=drops,jump_records=jumps,colors=sum(c[2]==COLOR_CHANGE for c in read),
                longest_mm=round(longest,6),end_mm=[v/10 for v in last])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',nargs='?',type=Path,default=Path('examples/shorebird-job'))
    print(json.dumps(readback(parser.parse_args().job),indent=2))
