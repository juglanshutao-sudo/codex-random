"""Rebuild three digital controls and evaluate all composites using the same observer model."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
# Ground truth for the bundled synthetic patch generator only.
REFERENCE=np.array([[.84,.115,.045],[.105,.635,.26]])

def linear(pixels):
    s=np.asarray(pixels).astype(float)/255
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)


def evaluate(rgb,targets):
    errs=linear(rgb)@REFERENCE.T-linear(targets)
    return dict(red_rmse=float(np.sqrt(np.mean(errs[:,:,0]**2))),
                cyan_rmse=float(np.sqrt(np.mean(errs[:,:,1]**2))),
                combined_rmse=float(np.sqrt(np.mean(errs**2))))


def main():
    def run(*args):
        subprocess.run([sys.executable,'-B',str(ROOT/'folio.py'),*map(str,args)],check=True,stdout=subprocess.DEVNULL)
    source=ROOT/'examples/tide'
    with Image.open(source/'red.png') as r, Image.open(source/'cyan.png') as c:
        target=np.stack((np.array(r),np.array(c)),axis=-1)
    with TemporaryDirectory() as td:
        temp=Path(td)
        run('calibrate',source,ROOT/'examples/simulated-patches.csv',temp/'project',
            '--kind','simulated','--source','Synthetic readings from a second display/filter model')
        results={}
        direct=np.stack((target[:,:,0],target[:,:,1],target[:,:,1]),axis=-1)
        results['direct_RGB_allocation']=evaluate(direct,target)
        for label,project in [('default_leaky',source),('calibrated',temp/'project')]:
            run('render',project,temp/label)
            with Image.open(temp/label/'composite.png') as output:
                results[label]=evaluate(np.asarray(output),target)
        conclusion=dict(kind='simulated, no hardware measurements',
                        image='tide',pixels=target.shape[0]*target.shape[1],
                        reference_matrix=REFERENCE.tolist(),controls=results)
        print(json.dumps(conclusion,indent=2))


if __name__=='__main__':
    main()
