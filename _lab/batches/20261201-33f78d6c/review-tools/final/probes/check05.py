from common import *
import struct,zipfile
src,d=setup('05');cli=src/'runfold.py'
def c(*args,code=0):return run(cli,*args,code=code)
def j(*args):return json.loads(c(*args).stdout)
print('work',d)
with zipfile.ZipFile(d.parent/'marker-samples.zip') as z:
    for name in z.namelist():
        if not(name.startswith('FADGIMarkerFiles/') and name.endswith('.wav')):continue
        key=name.split('/')[1];file=d/(key+'.wav');file.write_bytes(z.read(name))
        sheet=d/(key+'.json');c('export',file,'-o',sheet); plain=d/(key+'-noedit.wav');c('apply',file,sheet,plain);assert file.read_bytes()==plain.read_bytes()
        doc=json.loads(sheet.read_text());info=j('inspect',file);print(key,len(doc['cues']),len(file.read_bytes()),sh(file)[:12])
        if doc['cues']:
            i=doc['cues'][0];i['label']='Field correction';writej(sheet,doc);assert j('diff',file,sheet)['changes'][0]['id']==i['id'];new=d/(key+'-new.wav');j('apply',file,sheet,new);r=j('inspect',new);assert r['cues']==doc['cues'] and r['audio_sha256']==info['audio_sha256']
            chapters=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-of','json',new]))['chapters'];assert any(p.get('tags',{}).get('title')=='Field correction' for p in chapters)
def u(x):return struct.pack('<I',x)
def pack(tag,content,pad=b'\xab'):return tag+u(len(content))+content+(pad if len(content)%2 else b'')
def wave(*blocks):return pack(b'RIFF',b'WAVE'+b''.join(blocks))
fmt=pack(b'fmt ',struct.pack('<HHIIHH',1,2,48000,288000,6,24)); pcm=pack(b'data',bytes(range(60)));odd=pack(b'cust',b'raw')
def make_sheet(file,rows):
    s=j('export',file);s['cues']=rows;return writej(file.with_suffix('.json'),s)
f=d/'boundary.wav';f.write_bytes(wave(fmt,pack(b'CSET',struct.pack('<HHHH',1252,0,0,0)),pcm,odd))
rows=[dict(id=0,frame=0,label='€ group'),dict(id=4294967295,frame=9,label='')]
s=make_sheet(f,rows);new=d/'boundary-new.wav';print(j('apply',f,s,new));i=j('inspect',new);assert i['cues']==rows and odd in new.read_bytes() and pcm in new.read_bytes();print('reopened CP1252 on first/last frames',i['cues'])
print('refusing overwrite',c('apply',f,s,new,code=2).stderr.strip())
rows[-1]['frame']=10;writej(s,{**j('export',f),'cues':rows});bad=d/'bad.wav';print('frame boundary',c('apply',f,s,bad,code=2).stderr.strip());assert not bad.exists()
# RIFF smpl may carry sampler tuning metadata and cSampleLoops=0.
ident=7;cue=pack(b'cue ',u(1)+struct.pack('<II4sIII',ident,0,b'data',0,0,3))
f=d/'pitch-only.wav';f.write_bytes(wave(fmt,pack(b'smpl',struct.pack('<9I',0,0,20833,60,0,0,0,0,0)),cue,pcm))

rs=j('export',f)['cues'];rs[0]['frame']=4;s=make_sheet(f,rs)
assert j('inspect',f)['sampler_loops']==0
before=f.read_bytes();delta=j('diff',f,s);assert delta['changes'][0]['after']['frame']==4
moved=d/'moved.wav';r=j('apply',f,s,moved);assert j('inspect',moved)['cues']==rs and pcm in moved.read_bytes() and pack(b'smpl',struct.pack('<9I',0,0,20833,60,0,0,0,0,0)) in moved.read_bytes()
assert f.read_bytes()==before;print('W05-1 0-loop move',delta['changes'][0],sh(moved))
receipt=writej(d/'receipt.json',r);alias=d/'copy-other-name.wav';alias.write_bytes(moved.read_bytes())
print('fully verified',j('verify',alias,receipt,'--source',f)['verified']);assert j('verify',alias,receipt)['verified']==['whole_file','audio']
bad=d/'wrong-private.wav';b=alias.read_bytes().replace(struct.pack('<I',20833),struct.pack('<I',20832),1);bad.write_bytes(b);print('non-PCM changed',c('verify',bad,receipt,code=2).stderr.strip())
b=bytearray(alias.read_bytes());idx=b.index(b'data'+u(len(bytes(range(60)))))+8;b[idx]^=1;bad.write_bytes(b);print('audio changed',c('verify',bad,receipt,code=2).stderr.strip())
print('wrong master',c('verify',alias,receipt,'--source',d/'boundary.wav',code=2).stderr.strip())
loopmeta=pack(b'smpl',struct.pack('<9I',0,0,20833,60,0,0,0,1,0)+struct.pack('<6I',7,0,1,6,0,0))
f=d/'one-loop.wav';f.write_bytes(wave(fmt,loopmeta,cue,pcm));assert j('inspect',f)['sampler_loops']==1
rs=j('export',f)['cues'];rs[0]['frame']=4;s=make_sheet(f,rs);print('real loop blocked',c('apply',f,s,d/'no-move.wav',code=2).stderr.strip());assert not (d/'no-move.wav').exists()
rs[0].update(frame=3,label='Loop 1');s=make_sheet(f,rs);n=d/'relabel.wav';j('apply',f,s,n);assert loopmeta in n.read_bytes() and j('inspect',n)['cues']==rs
