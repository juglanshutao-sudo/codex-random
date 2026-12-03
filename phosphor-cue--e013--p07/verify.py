"""Replay archived examples through the CLI and FFmpeg; print the comparison record."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parent
track = ROOT/'examples/night-line.cdg'

def cli(*args, code=0):
    result=sp.run([sys.executable,'-B',str(ROOT/'phosphor.py'),*map(str,args)],capture_output=True)
    assert result.returncode == code,(args,result.returncode,result.stderr)
    return result

def ff(*args):
    return sp.check_output(['ffmpeg','-v','error',*map(str,args)])

def probe(file):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
                           'stream=codec_name,width,height,time_base,duration,nb_frames',
                           '-of','json',str(file)]))['streams']

def compare(work):
    output=work/'fresh.png'
    frames=[]
    raw=track.read_bytes()
    # Exact external RGB hits at two lyric cues. For scrolls, retain disagreements too.
    for n,expected in [(1350,0),(2070,None),(2090,None),(2170,None),(3750,0),(4580,0)]:
        last=next(i for i in range(n,-1,-1) if raw[i*24]&63 == 9)
        cli('frame',track,'--packet',n,'-o',output)
        with Image.open(output) as image:
            ours=image.convert('RGBA')
            assert ours.size==(288,192)
            rgb=ours.convert('RGB').tobytes()
            if n==4580:
                assert set(ours.getchannel('A').tobytes())=={174,255}
        ffmpeg=ff('-f','cdg','-i',track,'-vf',
                  f'select=eq(pts\\,{last}),crop=288:192:6:12,format=rgb24',
                  '-fps_mode','passthrough','-frames:v','1','-f','rawvideo','pipe:1')
        assert len(ffmpeg)==len(rgb)
        different=sum(ffmpeg[i:i+3]!=rgb[i:i+3] for i in range(0,len(rgb),3))
        if expected is not None:
            assert different==expected,(n,different)
        frames.append(dict(target_packet=n,ffmpeg_pts=last,total_pixels=288*192,
                           different_rgb_pixels=different,ours_rgb=sha256(rgb).hexdigest(),
                           ffmpeg_rgb=sha256(ffmpeg).hexdigest()))
    return frames

def main():
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        work=Path(directory)
        frames=compare(work)
        timeline=cli('scan',track)
        assert timeline.stdout==(ROOT/'evidence/v1/timeline.tsv').read_bytes()
        rows=list(csv.DictReader(io.StringIO(timeline.stdout.decode()),delimiter='\t'))
        raw = track.read_bytes()
        assert len(rows)==sum(raw[i]&63==9 for i in range(0,len(raw),24))
        assert len({r['instruction'] for r in rows})==9
        invalid=ROOT/'examples/diagnostic.cdg'
        diag=cli('scan',invalid,'--format','jsonl',code=1)
        damaged=work/'partial.cdg'
        damaged.write_bytes(invalid.read_bytes()+b'\x09')
        partial=cli('frame',damaged,'-o',work/'unwritten.png',code=2)
        assert not (work/'unwritten.png').exists()
        probe_input=work/'sample.cdg'
        probe_input.write_bytes(track.read_bytes())
        alias=work/'alias.png'
        alias.symlink_to(probe_input)
        cli('frame',probe_input,'-o',alias,code=2)
        assert probe_input.read_bytes()==track.read_bytes()
        # Both a symbolic clock and its exact slot must yield the same PNG.
        a,b=work/'a.png',work/'b.png'
        cli('frame',track,'--at','00:04.5','-o',a)
        cli('frame',track,'--packet',1350,'-o',b)
        assert a.read_bytes()==b.read_bytes()==(ROOT/'evidence/v1/dusk.png').read_bytes()
        # Decode the MP4's complete audio/video streams, not just the header.
        movie=ROOT/'evidence/v1/night-line.mp4'
        ff('-i',movie,'-f','null','-')
        print(json.dumps(dict(input=probe(track),input_sha256=sha256(track.read_bytes()).hexdigest(),
                              command_count=len(rows),samples=frames,mp4=probe(movie),
                              diagnostics=[json.loads(line) for line in diag.stdout.splitlines()],
                              truncated=partial.stderr.decode().strip()),indent=2))

if __name__=='__main__':
    main()
