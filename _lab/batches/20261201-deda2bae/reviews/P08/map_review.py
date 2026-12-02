import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1]).resolve()
def run(ok,*args):
    p=subprocess.run([sys.executable,str(src/'resettle.py'),*map(str,args)],text=True,capture_output=True)
    print(args[0],p.returncode,(p.stdout+p.stderr).strip())
    assert (p.returncode==0)==ok
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); lib=d/'music'; lib.mkdir(); (lib/'disc').mkdir()
    raw=b'actual replacement bytes'; recording=lib/'disc'/'#take.wav';recording.write_bytes(raw)
    (lib/'alias').symlink_to(lib/'disc',target_is_directory=True)
    playlist=d/'old.m3u8';playlist.write_text('#EXTM3U\nold.wav\nhttps://example.org/radio\n')
    plan=d/'base.json';new=d/'ok.json'
    run(True,'scan',playlist,lib,plan)
    for path in ('alias/#take.wav','../old.m3u8'):
        run(False,'map',plan,2,lib,path,new,'--note','audition');assert not new.exists()
    run(False,'map',plan,3,lib,'disc/#take.wav',new,'--note','stream is not missing')
    run(True,'map',plan,2,lib,'disc/#take.wav',new,'--note','checked master')
    assert json.loads(new.read_text())['mappings']['2']['sha256']==hashlib.sha256(raw).hexdigest()
    dest=lib.rename(d/'moved');(dest/'mixes').mkdir()
    run(True,'export',new,dest,dest/'mixes'/'list.m3u8')
    lines=(dest/'mixes'/'list.m3u8').read_text().splitlines();print('OUTPUT',lines)
    assert lines==['#EXTM3U','./../disc/#take.wav','https://example.org/radio']
    run(True,'verify',dest/'mixes'/'list.m3u8',dest)
    (dest/'disc'/'#take.wav').write_bytes(b'other replacement bytes')
    run(False,'export',new,dest,dest/'changed.m3u8'); assert not (dest/'changed.m3u8').exists()
