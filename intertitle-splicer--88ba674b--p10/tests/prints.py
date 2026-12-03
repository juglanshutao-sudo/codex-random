"""Reopen both shipped films and check timed text against their UI exports."""
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
def main():
    for name,stem in [('harbour','example'),('roof','joint')]:
        video=ROOT/'sample'/f'{name}.webm';ledger=ROOT/'evidence'/f'{stem}-ledger.json'
        report=json.loads(ledger.read_text());vtt=(ROOT/'evidence'/f'{stem}.vtt').read_text()
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(video)]))
        [stream]=info['streams']
        assert stream['codec_name']=='vp9' and (stream['width'],stream['height'])==(840,386)
        assert int(stream['nb_read_frames'])==112 and float(info['format']['duration'])==28
        matches=re.findall(r'card-(\d)\n00:00:(\d\d).000 --> 00:00:(\d\d).000\n([^\n]+)\n〔([^\n]+)〕',vtt)
        assert [(int(i),int(a),int(b)) for i,a,b,_,_ in matches]==[(1,4,8),(2,12,16),(3,20,24)]
        for (_,_,_,text,credit),card in zip(matches,report['cards'],strict=True):
            assert text==card['text'] and credit==card['credit']
        if name=='roof':
            item=report['cards'][1];assert item['reading'][0]['note']=='借一轴线'
            assert item['source']['register'][1]=={'cue':'四角布','note':'借一轴线'}
        else:assert report['cards'][1]['mode']=='new' and report['cards'][1]['source'] is None
        print(f"{video.name}: {report['verdict']}; decoded 112 VP9 frames, 840x386, 28s; 3 VTT cue times and credits agree with the downloaded evidence ledger.")
if __name__=='__main__':main()
