"""Rerun the frozen local q8 model on source PCM decoded from both actual Git releases."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
h=Path(__file__).resolve().parent;repo=h.parents[4]
frozen=repo/'_lab/batches/20261202-ad336fbe1d/audio-check'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--runner',type=Path,default=os.environ.get('CLAP_RUNNER',str(frozen/'classify.mjs')),
                    help='classifier JS with @huggingface/transformers installed in its Node resolution path')
parser.add_argument('--model',type=Path,default=os.environ.get('CLAP_MODEL',str(frozen/'model')),
                    help='directory with the pinned model, tokenizer, config and onnx/model_quantized.onnx')
parser.add_argument('--node',default=os.environ.get('CLAP_NODE','node'))
args=parser.parse_args()
runner=args.runner.resolve()
model=args.model.resolve()
assert runner.read_bytes()==(frozen/'classify.mjs').read_bytes()
mh=hashlib.sha256((model/'onnx/model_quantized.onnx').read_bytes()).hexdigest()
assert mh=='3f559313ec268518193101007fc0569ee4b2cfac03e369091c50adb4795f5c5d'
samples={}; report={'model_sha256':mh}
with tempfile.TemporaryDirectory() as t:
    for name,rev,which in [('v1-galley','1fe26d3d','galley'),('v3-galley','58334d2a','galley'),('v3-harbor','58334d2a','harbor')]:
        wav=subprocess.check_output(['git','-C',repo,'show',rev+':galley-harbor--ad33--p11/audio/'+which+'.wav'])
        f=Path(t)/(name+'.f32');samples[name]=f
        subprocess.run(['ffmpeg','-v','error','-i','pipe:0','-ar','48000','-ac','1','-f','f32le',f],input=wav,check=True)
        report[name]={'wav_sha256':hashlib.sha256(wav).hexdigest()}
    out=subprocess.check_output([args.node,runner,model,*samples.values()],cwd=runner.parent,text=True)
    rows=[json.loads(s) for s in out.splitlines() if s.startswith('{')]
    for name,f in samples.items():
        scores=[next(y['score'] for y in x['scores'] if 'kitchen' in y['label']) for x in rows if x['file']==f.name]
        assert len(scores)==17
        report[name].update({'per_window_kitchen_score':scores,'kitchen_wins':sum(x>.5 for x in scores),'mean_kitchen_score':sum(scores)/len(scores)})
print(json.dumps(report,indent=2))
