"""Render and decode an independent frame-number / stereo-marker reel."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

ROOT=Path(__file__).resolve().parent
FF=['ffmpeg','-v','error','-threads','1','-filter_threads','1']


def wav(path,data):
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,48000,0,'NONE','not compressed'))
        f.writeframes(np.rint(data*32767).astype('<i2').tobytes())


def run_cli(action,sheet,*args):
    return subprocess.run([sys.executable,str(ROOT/'choir.py'),action,str(sheet),*map(str,args)],
                          capture_output=True,text=True)


def decode(path,kind):
    args=['-map','0:a:0','-ar','48000','-ac','2','-f','f32le'] if kind=='audio' else [
        '-map','0:v:0','-vf','scale=80:48','-pix_fmt','gray','-threads','1','-f','rawvideo']
    raw=subprocess.check_output([*FF,'-i',str(path),*args,'-'])
    return (np.frombuffer(raw,'<f4').reshape(-1,2) if kind=='audio'
            else np.frombuffer(raw,'u1').reshape(-1,48,80))


class Reel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='margin-choir-test-')
        cls.work=Path(cls.temp.name)
        frames=np.full((24,48,80),42,np.uint8)
        for i,frame in enumerate(frames):
            for bit in range(5):
                frame[:,(bit*16):(bit+1)*16]=220 if i & (1<<bit) else 24
        t=np.arange(96000)/48000
        src=np.column_stack([.27*np.sin(2*np.pi*(320*t+16*t*t)),.29*np.cos(2*np.pi*780*t)])
        wav(cls.work/'source.wav',src)
        for name,secs,hz in [('one',.5,1000),('two',.25,1300),('three',.25,1600)]:
            v=.3*np.sin(2*np.pi*hz*t[:round(secs*48000)])
            wav(cls.work/(name+'.wav'),np.column_stack([v,v]))
        subprocess.run([*FF,'-f','rawvideo','-pix_fmt','gray','-s','80x48','-r','12','-i','-',
                        '-i',str(cls.work/'source.wav'),'-c:v','ffv1','-c:a','flac',str(cls.work/'source.mkv')],
                       input=frames.tobytes(),check=True)
        (cls.work/'source.vtt').write_text('WEBVTT\n\nalpha\n00:00:01.000 --> 00:00:01.500 align:start\nA quiet line\ncontinues.\n')
        cls.sheet=cls.work/'test.json'
        cls.spec=dict(schema=1,video='source.mkv',captions='source.vtt',protected=[[8,12]],cues=[
            dict(id=name,start_frame=a,end_frame=b,mode='extend',clip=name+'.wav',text=name)
            for name,a,b in [('one',4,6),('two',6,6),('three',6,8)]])
        cls.sheet.write_text(json.dumps(cls.spec))
        cls.ed=cls.work/'edition'
        result=run_cli('render',cls.sheet,'--out',cls.ed)
        if result.returncode:
            raise RuntimeError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_locate_identifies_hold_and_resumed_source(self):
        def locate(frame):
            result=run_cli('locate',self.ed/'timing.json',frame)
            self.assertEqual(result.returncode,0,result.stderr)
            return json.loads(result.stdout)
        held=locate(11)
        self.assertEqual((held['source_frame'],held['kind'],held['output_samples'],held['voices']),
                         (5,'hold',[44000,48000],[{'id':'two','clip_samples':[4000,8000]}]))
        self.assertEqual((locate(16)['source_frame'],locate(16)['kind']), (8,'source'))
        self.assertEqual(run_cli('locate',self.ed/'timing.json',32).returncode,2)

    def test_decoded_frame_labels_through_three_edits(self):
        video=decode(self.ed/'described.mp4','video')
        labels=[sum(int(f[24,8+16*j]>128)*(1<<j) for j in range(5)) for f in video]
        expected=[*range(6),*[5]*7,6,7,7,*range(8,24)]
        self.assertEqual(labels,expected)

    def test_protected_stereo_waveform_and_clip_positions(self):
        source=decode(self.work/'source.mkv','audio')
        out=decode(self.ed/'described.mp4','audio')
        # 8 source frames plus 8 held frames: source frame 8 resumes at output frame 16.
        for c in range(2):
            a=source[8*4000:18*4000,c];b=out[16*4000:26*4000,c]
            self.assertGreater(np.corrcoef(a,b)[0,1],.995)
        for i,name in [(4,'one'),(10,'two'),(13,'three')]:
            clip=decode(self.work/(name+'.wav'),'audio')[:,0]
            wave_out=out[i*4000:i*4000+len(clip),0]
            self.assertGreater(np.corrcoef(clip,wave_out)[0,1],.91)

    def test_reopened_captions_and_timing(self):
        caps=(self.ed/'captions.vtt').read_text()
        self.assertIn('alpha\n00:00:01.667 --> 00:00:02.167 align:start\nA quiet line\ncontinues.',caps)
        embedded=subprocess.check_output([*FF,'-i',str(self.ed/'described.mp4'),'-map','0:s:0','-f','webvtt','-'],text=True)
        self.assertIn('00:01.667 --> 00:02.167',embedded)
        self.assertIn('A quiet line\ncontinues.',embedded)
        ledger=json.loads((self.ed/'timing.json').read_text())
        self.assertEqual([c['hold_frames'] for c in ledger['cues']],[4,3,1])
        self.assertEqual(ledger['output_frames'],32)


    def test_paragraphs_survive_embedded_export_with_later_dialogue(self):
        # Field mutation matches the reviewer's counterexample, including CRLF and a whitespace-only line.
        spec=json.loads((ROOT/'sample/edition.json').read_text())
        for field in ('video','captions'):
            spec[field]=str(ROOT/'sample'/spec[field])
        for cue in spec['cues']:
            cue['clip']=str(ROOT/'sample'/cue['clip'])
        spec['cues'][1]['text']='The lantern opens.\r\n \t\r\nA gold beam finds a torn red sail.'
        sheet=self.work/'paragraph.json'
        sheet.write_text(json.dumps(spec))
        out=self.work/'paragraph-edition'
        result=run_cli('render',sheet,'--out',out)
        self.assertEqual(result.returncode,0,result.stderr)
        embedded=subprocess.check_output([*FF,'-i',str(out/'described.mp4'),'-map','0:s:0','-f','webvtt','-'],text=True)
        def events(text):
            result=[]
            for block in text.strip().split('\n\n')[1:]:
                rows=block.splitlines()
                i=next(i for i,row in enumerate(rows) if '-->' in row)
                times=[t.removeprefix('00:') if t.count(':')==2 else t for t in rows[i].split(' --> ')]
                result.append((times,'\n'.join(rows[i+1:])))
            return result
        recovered=events(embedded)
        expected=events((ROOT/'edition/captions.vtt').read_text())
        expected[2]=(expected[2][0],'[Audio description] The lantern opens.\nA gold beam finds a torn red sail.')
        self.assertEqual(len(recovered),6)
        self.assertEqual(recovered,expected)
        self.assertEqual(events((out/'captions.vtt').read_text()),recovered)
        streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out/'described.mp4')]))['streams']
        self.assertEqual([s['tags']['language'] for s in streams if s['codec_type'] in ('audio','subtitle')],['eng','eng'])

    def test_illegal_inputs_and_existing_output(self):
        from copy import deepcopy
        cases=[]
        def case(i,edits,reason):
            spec=deepcopy(self.spec);spec['cues'][i].update(edits);cases.append((spec,reason))
        case(0,{'mode':'inline'},'exceeds inline')
        case(0,{'start_frame':9,'end_frame':10},'protected')
        case(0,{'start_frame':13,'end_frame':13},'protected')
        case(1,{'start_frame':5,'end_frame':6},'overlapping')
        case(2,{'id':'one'},'unique')
        for i,(spec,reason) in enumerate(cases):
            path=self.work/f'bad-{i}.json';path.write_text(json.dumps(spec))
            dest=self.work/f'bad-edition-{i}'
            result=run_cli('render',path,'--out',dest)
            self.assertEqual(result.returncode,2)
            self.assertIn(reason,result.stderr)
            self.assertFalse(dest.exists())
        self.assertIn('already exists',run_cli('render',self.sheet,'--out',self.ed).stderr)

if __name__=='__main__':
    unittest.main()
