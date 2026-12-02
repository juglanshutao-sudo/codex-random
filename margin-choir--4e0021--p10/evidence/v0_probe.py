"""Prove the first frame survives a two-frame freeze at a join."""
import subprocess
cmd = ['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=64x64:rate=4:duration=1','-filter_complex','[0:v]split[a][b];[a]trim=end_frame=1,tpad=stop_mode=clone:stop=2,setpts=PTS-STARTPTS[x];[b]trim=start_frame=1,setpts=PTS-STARTPTS[y];[x][y]concat=n=2:v=1:a=0','-f','framemd5','-']
rows = [line.split(',')[-1].strip() for line in subprocess.check_output(cmd,text=True).splitlines() if not line.startswith('#')]
assert len(rows)==6 and rows[0]==rows[1]==rows[2] and len(set(rows[2:]))==4
print('Four source frames, two inserted copies. Decoded frame hashes in order:')
print(*rows,sep='\n')
