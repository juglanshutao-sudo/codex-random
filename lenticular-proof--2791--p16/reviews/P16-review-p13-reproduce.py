import json,struct,zlib,sys,subprocess
from pathlib import Path
from PIL import Image

def run(*args):
 r=subprocess.run([sys.executable,'-B','proof.py',*args],capture_output=True,text=True)
 print(list(args),r.returncode,r.stdout.strip(),r.stderr.strip()); return r

job=json.loads(Path('demo/shoal.json').read_text())
img=Image.open('demo/proof/interlaced.png')
exif=Image.Exif();exif[274]=6
img.save('rotate.png',dpi=(600,600),exif=exif)
run('check','demo/shoal.json','rotate.png','rotation-audit')
img.save('anisotropic.png',dpi=(600,300))
run('check','demo/shoal.json','anisotropic.png','anisotropic-check')
def chunk(t,d):
 return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
for i in (0,1):
 # Two distinct opaque 16-bit RGB images that match if their eight low bits are discarded.
 rgb=struct.pack('>HHH',0x2300+i,0x4500+i,0x6700+i)
 ihdr=struct.pack('>IIBBBBB',64,16,16,2,0,0,0)
 Path(f'high{i}.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',ihdr)+chunk(b'IDAT',zlib.compress((b'\0'+rgb*64)*16))+chunk(b'IEND',b''))
run('init','high.json','high0.png','high1.png')
run('build','high.json','high-proof')
print('16-bit decoded as:',[(Image.open(f'high{i}.png').mode,Image.open(f'high{i}.png').getpixel((0,0))) for i in (0,1)])
for filename in ('demo/proof/interlaced.png','demo/proof/pitch-chart.png','demo/tilt.gif'):
 with Image.open(filename) as im:
  print(filename,im.size,im.info.get('dpi'),im.n_frames)
job['calibration'].update(step="0.000000001",side=3)
Path('demo/too-fine.json').write_text(json.dumps(job))
run('chart','demo/too-fine.json','fine')
with Image.open('fine/pitch-chart.png') as im:
 strips={im.crop((543,403+118*i,3543,404+118*i)).tobytes() for i in range(7)}
 print('7 fine candidates / distinct bands:',len(strips))
