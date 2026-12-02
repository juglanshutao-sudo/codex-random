import json, shutil, subprocess, sys, tempfile
from pathlib import Path

src=Path(sys.argv[1]).resolve()
def cli(*args):
    p=subprocess.run([sys.executable,str(src/'resettle.py'),*map(str,args)],capture_output=True,text=True)
    print(args[0],p.returncode,(p.stdout+p.stderr).strip())
    return p
with tempfile.TemporaryDirectory() as t:
    work=Path(t)
    root=work/'Music'
    a='Live/Café.wav'
    b='Studio/Cafe\u0301.wav'
    for rel in [a,b]:
        dest=root/rel;dest.parent.mkdir(parents=True);dest.write_bytes(rel.encode())
    old=work/'old.m3u8';old.write_text('#EXTM3U\nM:/Other/Café.wav\nhttps://example.org/live\nM:/Other/Café.wav\n')
    plan=work/'plan.json'
    cli('scan',old,root,plan)
    cli('export',plan,root,root/'unresolved.m3u8')
    assert not (root/'unresolved.m3u8').exists()
    cli('choose',plan,2,'non-existent',work/'bad.json')
    first=work/'first.json';second=work/'second.json'
    cli('choose',plan,2,a,first);cli('choose',first,4,b,second);cli('show',second)
    root.rename(work/'Moved');root=work/'Moved';playlist=root/'ok.m3u8'
    cli('export',second,root,playlist);print('exported lines:',playlist.read_text().splitlines())
    cli('verify',playlist,root)
    (root/'new').mkdir();(root/'new'/'Café.wav').touch()
    cli('export',second,root,root/'stale.m3u8')
    hls=work/'hls.m3u8';hls.write_text('#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\nhttps://example.org/video.ts\n#EXT-X-ENDLIST\n')
    cli('scan',hls,root,work/'hls.json');cli('verify',hls,root)
    empty=work/'empty.m3u8';empty.write_text('#EXTM3U\n');cli('verify',empty,root)
    malformed=work/'malformed.json';malformed.write_text('{"format":"resettle-1","rows":[]}');cli('show',malformed)
