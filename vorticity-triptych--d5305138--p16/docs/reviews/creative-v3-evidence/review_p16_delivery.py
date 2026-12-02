"""Independent delivery/geometry/media review using the purely Git-materialized copy."""
from pathlib import Path
import copy,datetime,hashlib,json,os,platform,shutil,subprocess,sys,time
import numpy as np
from PIL import Image
E=Path(__file__).resolve().parent;ROOT=E/'clean-checkout';RUN=E/'delivery-01';RUN.mkdir(exist_ok=False);(RUN/'tmp').mkdir()
sys.path.insert(0,str(ROOT))
from tidal.core import Fluid
from tidal.comparison import Pair
COMMANDS=[];R={}
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(ROOT),'TMPDIR':str(RUN/'tmp')}
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save():dump(RUN/'result.json',R)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def arrhash(a):return hashlib.sha256(a.tobytes()).hexdigest()
def run(name,args,expected=0):
    argv=list(map(str,args));t=time.monotonic();stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();p=subprocess.run(argv,cwd=ROOT,env=ENV,text=True,capture_output=True)
    (RUN/(name+'.stdout.txt')).write_text(p.stdout);(RUN/(name+'.stderr.txt')).write_text(p.stderr)
    row={'name':name,'argv':argv,'cwd':str(ROOT),'started_at_utc':stamp,'seconds':time.monotonic()-t,'exit_code':p.returncode};COMMANDS.append(row);dump(RUN/'commands.json',COMMANDS);print(name,p.returncode,round(row['seconds'],3),flush=True)
    assert p.returncode==expected,(name,p.stderr[-1800:]);return p
def cli(name,*args,expected=0):return run(name,[sys.executable,'-m','tidal',*args],expected)
dump(RUN/'environment.json',{'reviewer':'/root/review_creative','implementation_participation':False,'python':sys.version,'numpy':np.__version__,'platform':platform.platform(),'source':'pure pinned Git blobs in clean-checkout, never working-tree pair cache'})
cp=ROOT/'outputs/v3/checkpoints';assert not list(cp.glob('pair-*.npz'))
R['initial_pair_npz_count']=0;part_index=[]
for manifest in sorted(cp.glob('*.parts.json')):
    m=json.loads(manifest.read_text());h=hashlib.sha256();length=0;parts=[]
    for i,item in enumerate(m['parts']):
        assert item['file']==f"{m['file']}.part-{i:03d}.bin"
        b=(cp/item['file']).read_bytes();assert len(b)==item['bytes'] and hashlib.sha256(b).hexdigest()==item['sha256'];h.update(b);length+=len(b);parts.append(item)
    assert h.hexdigest()==m['sha256'] and length==m['bytes'];part_index.append({'manifest':manifest.name,'bytes':length,'sha256':h.hexdigest(),'parts':parts})
assert len(part_index)==6 and sum(len(x['parts']) for x in part_index)==18
run('default-clean-restore',[sys.executable,'tools/checkpoint_parts.py','restore'])
for row in part_index:
    m=json.loads((cp/row['manifest']).read_text());assert sha(cp/m['file'])==row['sha256'] and (cp/m['file']).stat().st_size==row['bytes']
run('restore-idempotent',[sys.executable,'tools/checkpoint_parts.py','restore'])
R['parts']={'count':18,'checkpoints':part_index,'independent_part_and_concatenation_sha_verified':True,'restore_default_cli_exit':0,'restored_files':len(list(cp.glob('pair-*.npz')))};save()

negative=[];original=cp/'pair-0864.npz.parts.json';base=json.loads(original.read_text())
for label in ('missing-part','corrupt-part','reordered-parts','path-traversal','foreign-target','symlink-part'):
    case=RUN/label;case.mkdir();m=copy.deepcopy(base)
    for part in m['parts']:shutil.copyfile(cp/part['file'],case/part['file'])
    if label=='missing-part':(case/m['parts'][1]['file']).unlink()
    if label=='corrupt-part':
        p=case/m['parts'][1]['file'];b=bytearray(p.read_bytes());b[97]^=1;p.write_bytes(b)
    if label=='reordered-parts':m['parts'].reverse()
    if label=='path-traversal':m['parts'][0]['file']='../'+m['parts'][0]['file']
    if label=='foreign-target':(case/m['file']).write_bytes(b'reviewer unrelated destination must survive\n')
    if label=='symlink-part':p=case/m['parts'][0]['file'];p.unlink();p.symlink_to(cp/m['parts'][0]['file'])
    mf=case/original.name;dump(mf,m);before={p.name:('symlink:'+os.readlink(p) if p.is_symlink() else sha(p)) for p in case.iterdir()}
    p=run('parts-'+label,[sys.executable,'tools/checkpoint_parts.py','restore',mf],expected=2)
    after={p.name:('symlink:'+os.readlink(p) if p.is_symlink() else sha(p)) for p in case.iterdir()};assert before==after
    negative.append({'case':label,'exit_code':p.returncode,'before_sha256':before,'after_sha256':after,'preserved':True})
    # Preserve altered metadata, exact bytes/hash index and logs; part bytes are
    # reconstructible from the bound original plus stated one-byte mutation.
    for f in case.glob('*.bin'):f.unlink()
R['part_rejection_cases']=negative;save()

def geometry_arrays(z,meta):
    score=meta['score'];cfg=meta.get('config',meta.get('study'));nx,ny,scale=cfg['nx'],cfg['ny'],cfg['dye_scale'];frame=meta['frame']
    gap=0. if frame==0 else next(e['gap'] for e in reversed(score['apertures']) if e['frame']<=frame-1)
    assert gap==meta['gap'];x=(np.arange(nx)+.5)/nx;y=(np.arange(ny)+.5)/ny;g=score['geometry']
    fluid=~((abs(x[None,:]-g['gate_x'])<max(g['gate_width']/2,.52/nx)) & (abs(y[:,None]-.5)>=gap/2))
    umask=np.zeros((ny,nx+1),bool);vmask=np.zeros((ny+1,nx),bool);umask[:,1:-1]=fluid[:,:-1]&fluid[:,1:];vmask[1:-1]=fluid[:-1]&fluid[1:];dmask=np.kron(fluid,np.ones((scale,scale),bool))
    u,v,p=z['u'],z['v'],z['p'];assert all(np.isfinite(a).all() for a in z.values() if np.issubdtype(a.dtype,np.number));assert np.all(u[~umask]==0) and np.all(v[~vmask]==0) and np.all(p[~fluid]==0)
    for name in ('dye','control_dye','conservative_dye'):
        if name in z:assert np.all(z[name][:,~dmask]==0) and z[name].min()>=-1e-12
    div=(np.diff(u,axis=1)+np.diff(v,axis=0))*ny
    return {'frame':frame,'gap':gap,'max_fluid_divergence':float(abs(div[fluid]).max()),'closed_face_max':0,'solid_dye_count':0,'arrays':{k:{'dtype':a.dtype.str,'shape':list(a.shape),'sha256':arrhash(a)} for k,a in z.items() if k!='metadata'}}
states=[]
for frame in [288,576,864,1152,1440,1728]:
    path=cp/f'pair-{frame:04d}.npz'
    with np.load(path,allow_pickle=False) as file:z={k:file[k].copy() for k in file.files}
    meta=json.loads(str(z['metadata']));hdr={k:v for k,v in meta.items() if k!='pair_sha256'};h=hashlib.sha256(canonical(hdr).encode())
    for k in ('u','v','p','control_dye','conservative_dye'):a=z[k];h.update(a.dtype.str.encode());h.update(str(a.shape).encode());h.update(a.tobytes())
    assert h.hexdigest()==meta['pair_sha256']
    record=geometry_arrays(z,meta);pair=Pair.load(path);assert pair.frame==frame and pair.control.cfg.dye_dtype==pair.conservative.cfg.dye_dtype=='float64' and pair.control.cfg.scalar_velocity==pair.conservative.cfg.scalar_velocity=='rt0'
    master=ROOT/f'outputs/master/checkpoints/frame-{frame:04d}.npz'
    with np.load(master,allow_pickle=False) as old:
        assert all(np.array_equal(z[k],old[k]) for k in ('u','v','p'))
    record.update(complete_envelope_hash=meta['pair_sha256'],physical_hash=pair.physical_hash(),legacy_flow_arrays_byte_equal=True,ledger=meta['ledger']);states.append(record)
R['six_full_pair_envelopes_geometry_and_fair_flow']=states;save()

# Original V1 fault input, byte-bound old source, and geometry neighbours.
source=ROOT/'outputs/master/checkpoints/frame-0864.npz';source_sha=sha(source)
assert source_sha=='c4d454d93976278a0d1b849f3e551116ca259b6841245102428b58db6d80cb10'
with np.load(source,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
original_metadata=json.loads(str(data['metadata']));bad=copy.deepcopy(original_metadata);bad['gap']=0.;data['metadata']=np.array(json.dumps(bad,ensure_ascii=False));corrupt=RUN/'original-gap-trigger.npz';np.savez_compressed(corrupt,**data)
protected=RUN/'protected-output.npz';protected.write_bytes(b'reviewer unrelated existing bytes\n');before=sha(protected)
cli('original-gap-rejected','resume','--checkpoint',corrupt,'--frames',0,'--output',protected,expected=2);assert sha(protected)==before
fault_record={'source_path':'outputs/master/checkpoints/frame-0864.npz','source_sha256':source_sha,'original_gap':original_metadata['gap'],'mutated_gap':0.,'changed_array_names':[],'mutated_npz_sha256':sha(corrupt),'mutated_npz_bytes':corrupt.stat().st_size,'existing_output_unchanged':True,'actual_cli_exit':2}
cli('legacy-valid-migration','resume','--checkpoint',source,'--frames',0,'--output',RUN/'migrated-original.npz')
migrated=Fluid.load(RUN/'migrated-original.npz');assert migrated.frame==864 and migrated.gap==.52
mask_cases={}
for name,mutation in [('fluid-mask',lambda s:s.fluid.__setitem__((0,0),not s.fluid[0,0])),('face-mask',lambda s:s.open_u.__setitem__((0,0),True)),('closed-velocity',lambda s:s.u.__setitem__((0,0),.01)),('solid-dye',lambda s:s.dye.__setitem__((0,*np.argwhere(~s.dye_fluid)[0]),.25))]:
    sim=Fluid.load(source);mutation(sim)
    try:sim.save(RUN/(name+'.npz'));raise AssertionError(name+' accepted')
    except ValueError as err:mask_cases[name]=str(err)
    assert not (RUN/(name+'.npz')).exists()
R['P16-CR-001']={'status':'closed','original_trigger':fault_record,'legitimate_migration':{'format':'tidal-checkpoint-2','new_file_sha256':sha(RUN/'migrated-original.npz'),'loaded_frame':864},'mask_and_boundary_rejections':mask_cases}
save()
# Retain the exact transformation, metadata and compressed-file identities; clean
# reproducible derivative arrays only, never the original tracked master checkpoint.
dump(RUN/'original-gap-input-metadata.json',{'before':original_metadata,'after':bad})
dump(RUN/'derived-checkpoint-index.json',[{'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in [corrupt,RUN/'migrated-original.npz']])
corrupt.unlink();(RUN/'migrated-original.npz').unlink()

report=json.loads((ROOT/'outputs/v3/comparison-report.json').read_text())
assert all(sha(ROOT/p)==h for p,h in report['source_binding'].items())
R['comparison_nine_source_files_bound']=report['source_binding']
movies={'legacy':ROOT/'outputs/master/tidemarks.mp4','conservative':ROOT/'outputs/v3/tidemarks-conservative.mp4','comparison':ROOT/'outputs/v3/transport-comparison.mp4'};media={}
for label,path in movies.items():
    p=run(label+'-ffprobe',['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration','-of','json',path]);stream=json.loads(p.stdout)['streams'][0]
    assert stream['width']==1920 and stream['height']==1080 and stream['nb_read_frames']=='1728' and float(stream['duration'])==72 and stream['avg_frame_rate']=='24/1'
    run(label+'-full-decode',['ffmpeg','-xerror','-v','error','-i',path,'-f','null','-']);media[label]={'sha256':sha(path),'bytes':path.stat().st_size,'probe':stream,'full_decode_exit':0}
    frames=[24*t-1 for t in [1,8,16,23,25,32,40,47,49,56,64,71]];select='+'.join(f'eq(n\\,{n})' for n in frames)
    run(label+'-chapter-samples',['ffmpeg','-v','error','-i',path,'-vf',f'select={select},scale=480:-1,tile=4x3','-frames:v','1','-y',RUN/(label+'-chapter-samples.png')])
for t in (20,42,63):
    run('comparison-'+str(t)+'s-frame',['ffmpeg','-v','error','-i',movies['comparison'],'-vf',f'select=eq(n\\,{24*t-1})','-frames:v','1','-y',RUN/f'comparison-{t}s.png'])
assert media['legacy']['sha256']=='6c126cb2f92ca1ccaeb7901be7c90956fc5b01406a742df5517f8f19fe4a3358'
for name,h in report['movies_sha256'].items():assert sha(ROOT/'outputs/v3'/name)==h
prints=[]
for edition in ('master','v3'):
    for p in sorted((ROOT/'outputs'/edition/'prints').glob('*.png')):
        with Image.open(p) as im:
            im.load();assert im.size==(4200,2800);dpi=im.info.get('dpi');assert dpi and max(abs(v-300) for v in dpi)<.1
            prints.append({'path':str(p.relative_to(ROOT)),'pixels':list(im.size),'dpi':list(dpi),'sha256':sha(p)})
R['media']=media;R['print_images']=prints;R['complete']=True;save();print('P16 delivery/geometry/media probes complete',flush=True)
