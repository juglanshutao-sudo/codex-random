from pathlib import Path
import subprocess,sys,json,tempfile
sys.path.insert(0,str(Path('tools').resolve()))
from probe_native import measure,film
here=Path(__file__).parent
text='Watch the instrument panel carefully and wait for the green indicator before releasing the pressure valve.'
vtt='WEBVTT\n\ngauge\n00:00.000 --> 00:02.000\n'+text+'\n'
with tempfile.TemporaryDirectory() as td:
    t=Path(td); (t/'cue.vtt').write_text(vtt); (t/'marks.json').write_text('{"regions":[]}')
    cmd=[sys.executable,'-B','clearance.py',str(t/'cue.vtt'),str(t/'marks.json'),'--out',str(t/'out')]
    print(cmd,subprocess.run(cmd,check=True,text=True,capture_output=True).stdout)
    film(t/'movie.webm',2)
    for key,track in [('input',vtt),('export',(t/'out'/'captions.vtt').read_text())]:
        meas=measure(track,t/'movie.webm',[1],t/key)
        print(key,meas['results'][0])
        (here/(key+'-longline.png')).write_bytes((t/key/'native-01.png').read_bytes())
