"""Independent mass accounting, manufactured fields and true restart on pure Git copy."""
from pathlib import Path
import copy,csv,datetime,hashlib,json,math,os,platform,subprocess,sys,time
import numpy as np
E=Path(__file__).resolve().parent;ROOT=E/'clean-checkout';RUN=E/'numerics-01';RUN.mkdir(exist_ok=False);(RUN/'tmp').mkdir();sys.path.insert(0,str(ROOT))
from tidal.core import Fluid,Config
from tidal.comparison import Pair
from tidal.transport import advect_fct,fine_faces
COMMANDS=[];R={};ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(ROOT),'TMPDIR':str(RUN/'tmp'),'MPLCONFIGDIR':str(RUN/'tmp/matplotlib')}
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save():dump(RUN/'result.json',R)
def run(name,args,expected=0):
    argv=list(map(str,args));t=time.monotonic();stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();p=subprocess.run(argv,cwd=ROOT,env=ENV,text=True,capture_output=True)
    (RUN/(name+'.stdout.txt')).write_text(p.stdout);(RUN/(name+'.stderr.txt')).write_text(p.stderr);row={'name':name,'argv':argv,'cwd':str(ROOT),'started_at_utc':stamp,'seconds':time.monotonic()-t,'exit_code':p.returncode};COMMANDS.append(row);dump(RUN/'commands.json',COMMANDS);print(name,p.returncode,round(row['seconds'],3),flush=True);assert p.returncode==expected,(name,p.stderr[-1800:]);return p
def cli(name,*args,expected=0):return run(name,[sys.executable,'-m','tidal',*args],expected)
def api(name,fn):
    t=time.monotonic();stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();v=fn();dump(RUN/(name+'.json'),v);COMMANDS.append({'name':name,'operation':'reviewer Python probe in review_p16_numerics.py','started_at_utc':stamp,'seconds':time.monotonic()-t,'exit_code':0});dump(RUN/'commands.json',COMMANDS);print(name,'passed',round(time.monotonic()-t,3),flush=True);return v
dump(RUN/'environment.json',{'python':sys.version,'numpy':np.__version__,'platform':platform.platform(),'reviewer':'/root/review_creative','implementation_participation':False})
score=json.loads((ROOT/'recipes/tidal-seam.json').read_text());study=json.loads((ROOT/'recipes/transport-study-v3.json').read_text())
METHODS=('bounded-maccormack','fct-mc-ssp2')
with (ROOT/'outputs/v3/mass-ledger.csv').open() as f:raw=list(csv.DictReader(f))
rows={m:[{k:(v if k=='method' else float(v)) for k,v in r.items()} for r in raw if r['method']==m] for m in METHODS}

def ledger_check():
    result={}
    for method,rs in rows.items():
        assert [int(r['frame']) for r in rs]==list(range(1,1729));previous={};max_balance=max_difference=max_residual=0.
        for row in rs:
            assert all(math.isfinite(v) for k,v in row.items() if k!='method')
            assert row['closed_face_max']==0 and row['dye_min']>=-1e-12 and row['dye_max']<=4+1e-12
            for col in ('blue','ochre'):
                expected=row['deposited_'+col]-row['decay_sink_'+col]-row['saturation_sink_'+col]-row['geometry_sink_'+col]
                max_balance=max(max_balance,abs(expected-row['expected_'+col]))
                delta_expected=row['expected_'+col]-previous.get('expected_'+col,0.)
                delta_independent=sum(sign*(row[k+'_'+col]-previous.get(k+'_'+col,0.)) for k,sign in [('deposited',1),('decay_sink',-1),('saturation_sink',-1),('geometry_sink',-1)])
                max_difference=max(max_difference,abs(delta_expected-delta_independent))
                max_residual=max(max_residual,abs((row['mass_'+col]-row['expected_'+col])-row['residual_'+col]))
            assert row['transport_seconds']>=previous.get('transport_seconds',0.) and row['scalar_subcycles']>=previous.get('scalar_subcycles',0.)
            previous=row
        assert max_balance<1e-13 and max_difference<1e-14 and max_residual<1e-14
        last=rs[-1];deposited=last['deposited_blue']+last['deposited_ochre'];res=last['residual_blue']+last['residual_ochre']
        result[method]={'frames':len(rs),'max_independent_cumulative_balance_error':max_balance,'max_independent_step_difference_error':max_difference,'max_residual_recompute_error':max_residual,'max_abs_total_residual_over_cumulative_deposit':max(abs(r['mass_blue']+r['mass_ochre']-r['expected_blue']-r['expected_ochre'])/(r['deposited_blue']+r['deposited_ochre']) for r in rs),'final_signed_residual':res,'final_relative_residual':res/deposited,'final_measured_mass':last['mass_blue']+last['mass_ochre'],'final_expected_mass':last['expected_blue']+last['expected_ochre'],'total_deposited':deposited,'transport_seconds':last['transport_seconds'],'scalar_subcycles':int(last['scalar_subcycles']),'maximum_projected_divergence':max(r['projected_divergence_linf'] for r in rs),'maximum_saturation_sink':max(abs(r['saturation_sink_blue'])+abs(r['saturation_sink_ochre']) for r in rs),'maximum_geometry_sink':max(abs(r['geometry_sink_blue'])+abs(r['geometry_sink_ochre']) for r in rs)}
    assert all(a['deposited_'+c]==b['deposited_'+c] and a['expected_'+c]==b['expected_'+c] for a,b in zip(rows[METHODS[0]],rows[METHODS[1]]) for c in ('blue','ochre'))
    result['common_deposit_and_expected_each_frame']=True
    result['observed_transport_time_ratio']=result[METHODS[1]]['transport_seconds']/result[METHODS[0]]['transport_seconds']
    checkpoint_matches=[]
    for frame in range(288,1729,288):
        path=ROOT/f'outputs/v3/checkpoints/pair-{frame:04d}.npz'
        with np.load(path,allow_pickle=False) as z:
            meta=json.loads(str(z['metadata']));area=np.longdouble(1/(meta['study']['ny']*meta['study']['dye_scale']))**2
            for method,key in zip(METHODS,('control_dye','conservative_dye')):
                q=z[key].astype(np.longdouble);actual=q.sum(axis=(1,2))*area;row=rows[method][frame-1];err=max(abs(float(actual[i])-row['mass_'+col]) for i,col in enumerate(('blue','ochre')));assert err<5e-15
                checkpoint_matches.append({'frame':frame,'method':method,'longdouble_array_mass':list(map(float,actual)),'max_csv_mass_difference':err})
    result['checkpoint_mass_oracle']=checkpoint_matches
    return result
R['independent_primary_ledger']=api('primary-ledger-difference',ledger_check);save()

def conservative_oracle():
    # Construct a solenoidal field by discrete curl of a reviewer-defined corner
    # streamfunction. This never calls the pressure solver or fine_faces as oracle.
    ny,nx=22,31;h=1/ny;Y,X=np.mgrid[:ny+1,:nx+1];psi=.012*np.sin(np.pi*X/nx)**2*np.sin(np.pi*Y/ny)**2
    mask=np.ones((ny,nx),bool);mask[:9,15]=False;mask[15:,15]=False
    for y,x in np.argwhere(~mask):psi[y:y+2,x:x+2]=0
    psi[0]=psi[-1]=0;psi[:,0]=psi[:,-1]=0
    u=np.diff(psi,axis=0)/h;v=-np.diff(psi,axis=1)/h
    um=np.zeros_like(u,dtype=bool);vm=np.zeros_like(v,dtype=bool);um[:,1:-1]=mask[:,:-1]&mask[:,1:];vm[1:-1]=mask[:-1]&mask[1:]
    assert np.all(u[~um]==0) and np.all(v[~vm]==0);div=(np.diff(u,axis=1)+np.diff(v,axis=0))/h;assert abs(div[mask]).max()<1e-12
    rng=np.random.default_rng(3619);q=rng.uniform(.05,.95,(ny,nx));q[~mask]=0;initial=q.copy();m0=np.longdouble(q).sum();peak=q.max();max_cfl=0;cycles=0
    for i in range(31):
        q,stat=advect_fct(q,u,v,mask,h,.27,.61);max_cfl=max(max_cfl,stat['outgoing_cfl']);cycles+=stat['subcycles']
        assert q.min()>=-1e-12 and q.max()<=peak+1e-10 and np.all(q[~mask]==0)
    err=float(abs(np.longdouble(q).sum()-m0)/m0);assert err<1e-13 and max_cfl<=.61+1e-12 and cycles>31
    constant=mask.astype(float)*.42;actual,_=advect_fct(constant,u,v,mask,h,.27,.61);constant_error=float(abs(actual-constant).max());assert constant_error<1e-13
    zero,_=advect_fct(initial,np.zeros_like(u),np.zeros_like(v),mask,h,100,.61);assert np.array_equal(zero,initial)
    two,stat=advect_fct(np.array([[1.,0.]]),np.array([[0.,1.,0.]]),np.zeros((2,2)),np.ones((1,2),bool),1.,.2,.8)
    assert np.max(abs(two-np.array([[.82,.18]])))<2e-16
    try:advect_fct(initial,u*1e7,v*1e7,mask,h,1.,.61);raise AssertionError('unsafe subcycle limit accepted')
    except ValueError as e:limit=str(e)
    return {'grid':[nx,ny],'seed':3619,'steps':31,'dt':.27,'cfl_limit':.61,'divergence_linf':float(abs(div[mask]).max()),'relative_longdouble_mass_error':err,'initial_peak':float(peak),'final_peak':float(q.max()),'minimum':float(q.min()),'total_scalar_subcycles':cycles,'maximum_outgoing_cfl':max_cfl,'constant_scalar_error':constant_error,'zero_velocity_exact_identity':True,'two_cell_known_ssp2_answer':two.tolist(),'over_256_subcycles_rejected':limit,'method':'corner streamfunction analytic discrete-curl divergence; independently summed conserved scalar; no pressure/flux implementation used as oracle'}
R['independent_closed_flow_oracle']=api('closed-flow-conservation-oracle',conservative_oracle);save()

# Two actual CLI restart paths at the opening aperture, with full-resolution arrays.
base=ROOT/'outputs/v3/checkpoints/pair-0576.npz'
cli('pair-24-direct','resume-pair','--checkpoint',base,'--frames',24,'--output',RUN/'pair-direct-0600.npz')
cli('pair-12-first','resume-pair','--checkpoint',base,'--frames',12,'--output',RUN/'pair-split-0588.npz')
cli('pair-12-second','resume-pair','--checkpoint',RUN/'pair-split-0588.npz','--frames',12,'--output',RUN/'pair-split-0600.npz')
a=Pair.load(RUN/'pair-direct-0600.npz');b=Pair.load(RUN/'pair-split-0600.npz')
assert a.physical_hash()==b.physical_hash() and a.flow_chain==b.flow_chain and a.frame==600 and a.control.gap==.13
for sa,sb in zip(a.fields,b.fields):
    assert all(np.array_equal(getattr(sa,k),getattr(sb,k)) for k in ('u','v','p','dye'))
for method in METHODS:
    assert {k:v for k,v in a.ledger[method].items() if k!='transport_seconds'}=={k:v for k,v in b.ledger[method].items() if k!='transport_seconds'}
# Independently compare the resumed state and carried ledger to the frozen CSV at600.
matches={}
for sim,method in zip(a.fields,METHODS):
    actual=sim.dye.astype(np.longdouble).sum(axis=(1,2))*np.longdouble(a.area);row=rows[method][599];errors={c:float(actual[i])-row['mass_'+c] for i,c in enumerate(('blue','ochre'))};assert max(map(abs,errors.values()))<2e-14
    for k in ('expected','deposited','decay_sink','geometry_sink','saturation_sink','advection_defect_sum','max_abs_residual'):
        if k!='max_abs_residual':
            csvname='advection_defect' if k=='advection_defect_sum' else k
            assert max(abs(a.ledger[method][k][i]-row[csvname+'_'+c]) for i,c in enumerate(('blue','ochre')))<2e-14
    matches[method]={'csv_mass_difference':errors,'transport_subcycles':a.ledger[method]['scalar_subcycles']}
R['actual_full_resolution_resume']={'start_frame':576,'end_frame':600,'direct_frames':24,'split_frames':[12,12],'physical_sha256':a.physical_hash(),'complete_envelope_sha256_direct':a.state_hash(),'complete_envelope_sha256_split':b.state_hash(),'envelopes_include_distinct_actual_timings':a.state_hash()!=b.state_hash(),'flow_chain':a.flow_chain,'all_arrays_byte_equal':True,'all_nontiming_ledgers_equal':True,'end_gap':a.control.gap,'matches_primary_csv':matches}
save()

def full_small():
    s=copy.deepcopy(study);s.update(nx=40,ny=24,dye_scale=2,transport_cfl=.57);pair=Pair(s,score);out=[];maxdiv=0;maxmass=0;opening=[]
    for i in range(1728):
        rs=pair.step();out.extend(rs)
        u,v=pair.control.u,pair.control.v;div=(np.diff(u,axis=1)+np.diff(v,axis=0))/pair.control.h;maxdiv=max(maxdiv,float(abs(div[pair.control.fluid]).max()))
        assert np.all(u[~pair.control.open_u]==0) and np.all(v[~pair.control.open_v]==0)
        for sim in pair.fields:assert np.isfinite(sim.dye).all() and np.all(sim.dye[:,~sim.dye_fluid]==0)
        row=rs[1];expected=sum(pair.ledger[METHODS[1]]['deposited'])-sum(pair.ledger[METHODS[1]]['decay_sink'])-sum(pair.ledger[METHODS[1]]['saturation_sink'])-sum(pair.ledger[METHODS[1]]['geometry_sink']);actual=float(pair.conservative.dye.astype(np.longdouble).sum()*np.longdouble(pair.area));maxmass=max(maxmass,abs(actual-expected))
        if pair.frame in (576,577,588,589,600,601,660,661):opening.append({'frame':pair.frame,'gap':pair.control.gap,'components':pair.control.components})
    with (RUN/'independent-small-full-trajectory.csv').open('w',newline='') as f:writer=csv.DictWriter(f,fieldnames=out[0]);writer.writeheader();writer.writerows(out)
    assert maxdiv<1e-9 and maxmass<1e-12
    return {'study':s,'frames':1728,'seconds':72,'rows':len(out),'max_independent_flow_divergence':maxdiv,'max_independent_longdouble_mass_vs_input_minus_sinks':maxmass,'open_boundaries':opening,'final_physical_sha256':pair.physical_hash(),'ledger':pair.ledger,'max_scalar_cfl':pair.max_scalar_cfl,'max_fine_divergence':pair.max_fine_divergence,'scope':'complete new numerical trajectory at a declared smaller grid, no film encoding; not a replacement for rerendering the expensive primary grid'}
R['new_full_duration_small_grid']=api('small-full-duration-independent-probe',full_small);save()

# Positive legacy CLI continuation across the same geometry transition.
cli('legacy-12-real-resume','resume','--checkpoint',ROOT/'outputs/master/checkpoints/frame-0576.npz','--frames',12,'--output',RUN/'legacy-0588.npz')
old=Fluid.load(RUN/'legacy-0588.npz');pair588=Pair.load(RUN/'pair-split-0588.npz');assert old.gap==.065 and all(np.array_equal(getattr(old,k),getattr(pair588.control,k)) for k in ('u','v','p'))
R['legacy_real_resume']={'frame':588,'gap':old.gap,'matches_pair_common_flow_arrays':True,'state_sha256':old.state_hash()};save()
cli('analytic-transport-matrix','transport-probe','--output',RUN/'analytic-translation')
run('all-owner-tests',[sys.executable,'-m','unittest','discover','-s','tests','-v'])

# Packaging/release verification command now executes from clean tracked content.
run('release-manifest-verify',[sys.executable,'tools/release_manifest.py','verify'])
# Preserve exact derived file metadata/array identities, then discard reproducible
# full-array duplicates. All original clean restored checkpoints remain until review ends.
index=[]
for path in RUN.glob('*.npz'):
    with np.load(path,allow_pickle=False) as z:
        arrays={k:{'dtype':z[k].dtype.str,'shape':list(z[k].shape),'array_sha256':hashlib.sha256(z[k].tobytes()).hexdigest()} for k in z.files if k!='metadata'};meta=json.loads(str(z['metadata']))
    index.append({'file':path.name,'bytes':path.stat().st_size,'sha256':sha(path),'metadata':meta,'arrays':arrays})
dump(RUN/'derived-array-index.json',index)
for path in RUN.glob('*.npz'):path.unlink()
R['complete']=True;save();print('P16 numerical independent probes complete',flush=True)
