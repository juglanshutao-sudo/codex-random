from pathlib import Path
from PIL import Image
import subprocess,sys,json,hashlib
import numpy as np
root,out=map(Path,sys.argv[1:])
def run(*args):
    return subprocess.run([sys.executable,'-B',str(root/'patchkiln.py'),*map(str,args)],capture_output=True,text=True)
def save(name,x):
    path=out/name
    Image.fromarray(x).save(path)
    return path
def read(path):
    with Image.open(path) as im:return np.asarray(im)
rng=np.random.default_rng(530)
img=rng.integers(0,256,(29,35,3),dtype=np.uint8)
photo=save('rgb_input.png',img)
mask=np.zeros((29,35),np.uint8)
mask[5:23,6:25]=255
maskfile=save('rect_mask.png',mask)
model=root/'examples/model.npz'
result=out/'rgb_out.png'
p=run('restore',photo,maskfile,model,result)
assert p.returncode==0,p.stderr
gray=np.asarray(Image.fromarray(img).convert('L'))
recon=read(result)
assert np.array_equal(recon[mask==0],gray[mask==0])
print('RGB known pixels preserved:',len(recon[mask==0]),'of',len(gray[mask==0]))
img[mask>0]=255-img[mask>0]
altered=save('rgb_different_under_mask.png',img)
changed=out/'altered.png'
assert run('restore',altered,maskfile,model,changed).returncode==0
assert np.array_equal(recon,read(changed))
print('masked target replaced: identical outputs')
flat=save('flat.png',np.full((29,35),117,np.uint8))
res=run('restore',flat,maskfile,model,out/'flat-out.png')
assert res.returncode==0
print('constant-image diagnostics:',json.loads(res.stdout))
before=result.read_bytes()
p=run('restore',photo,save('empty_obs.png',np.full_like(mask,255)),model,result)
assert p.returncode==2 and before==result.read_bytes()
print('full mask error preserved existing file')
small=out/'two.npz'
assert run('train',root/'examples/architecture.png',small,'--atoms',2,'--side',3,'--samples',120).returncode==0
bad=run('restore',photo,maskfile,small,out/'two-output.png')
print('two-atom default restore:',bad.returncode,bad.stderr.strip())
good=run('restore',photo,maskfile,small,out/'two-output.png','--sparsity',2)
print('two-atom explicit restore:',good.returncode)
assert good.returncode==0
