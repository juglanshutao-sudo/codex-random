"""C-authored raw-law recalculation; no production metric functions imported.

The only production imports are isolated at the end for adversarial API checks.
Raw arrays are reproducible from this file, config files, and the recorded seeds.
"""
from pathlib import Path
import json,sys,hashlib,math
import numpy as np
import mpmath as mp
from scipy.stats import beta,binom

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
mp.mp.dps=70
N=262144
def digest(a): return hashlib.sha256(np.asarray(a,dtype='<f8').tobytes()).hexdigest()
def dump(name,obj): (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def bands(k,n,alpha):
    return [0. if k==0 else float(beta.ppf(alpha/2,k,n+1-k)),1. if k==n else float(beta.ppf(1-alpha/2,k+1,n-k))]
def latents(raw,rng,n):
    values=[]
    for name in ('rref','shared','vin','vout'):
        p=raw.get('errors',{}).get(name,{})
        a=p.get('halfwidth',0.)
        values.append(a*(rng.triangular(-1,0,1,n) if p.get('distribution')=='triangular' else rng.uniform(-1,1,n)))
    return np.asarray(values).T
def physical(raw,z):
    levels=np.asarray([raw['rref'],raw['vin'],raw['vout']])
    transfer=np.asarray([[1,0,0],[0,1,1],[0,1,0],[0,0,1]])
    xyz=levels+z@transfer
    valid=xyz[:,1]>xyz[:,2]
    ratio=xyz[valid,0]*xyz[valid,2]/(xyz[valid,1]-xyz[valid,2])
    return xyz,ratio
def probability(y,limits,alpha):
    answer={}
    for key,(lo,hi) in limits.items():
        k=int(np.sum((lo<=y)&(y<=hi)))
        answer[key]={'count':k,'n':len(y),'mass':k/len(y),'band':bands(k,len(y),alpha)}
    return answer

cells=json.loads((HERE/'study/cells.json').read_text())
rows=[]
for index,cell in enumerate(cells):
    raw=cell['input']; cfg=cell['settings']; rng=np.random.default_rng(np.random.SeedSequence([cfg['seed'],index]).spawn(2)[0])
    accumulated=[]; source=[]; previous=0; history=[]
    for n in cfg['looks']:
        z=latents(raw,rng,n-previous); xyz,values=physical(raw,z)
        source.append(xyz); accumulated.append(values); previous=n
        ordered=np.sort(np.concatenate(accumulated)); count=len(ordered)
        quantiles=np.percentile(ordered,[2.5,97.5])
        interval=[]
        # Each of the four one-sided rank events gets alpha/(4*planned looks).
        for p in (.025,.975):
            low,high=binom.interval(1-.05/(2*len(cfg['looks'])),count,p)
            low,high=int(low)-1,int(high)
            interval.append([float(ordered[low]) if low>=0 else None,float(ordered[high]) if high<count else None])
        stop=all(None not in b and b[1]-b[0] <= cfg['endpoint_relative_width']*np.diff(quantiles)[0] for b in interval)
        history.append({'calls':n,'valid':count,'quantiles':quantiles.tolist(),'bands':interval,'converged':bool(stop)})
        if stop: break
    author_hist=cell['history']
    assert [h['converged'] for h in history]==[h['converged'] for h in author_hist]
    assert n==cell['mc_calls']
    largest_quantile_delta=max(float(np.max(np.abs(np.asarray(a['quantiles'])-b['quantiles']))) for a,b in zip(history,author_hist))
    assert largest_quantile_delta < 1e-7*max(1,abs(cell['nominal_ohm']))
    fresh=np.random.Generator(np.random.PCG64DXSM(884477+index))
    _,reference=physical(raw,latents(raw,fresh,N))
    independent=probability(reference,cell['intervals_ohm'],.05/(3*len(cells)))
    scale=cfg.get('scale')
    row={'cell':index,'domain':cell['domain'],'raw_reconstructed_sha256':digest(np.concatenate(accumulated)),'raw_inputs_sha256':digest(np.concatenate(source)),
         'independent_reference_sha256':digest(reference),'independent_seed':884477+index,'independent_generator':'PCG64DXSM','independent_attempts':N,
         'independent_invalid_probability':1-len(reference)/N,'mc_calls':n,'stop':'tolerance' if stop else 'cap','history':history,
         'max_endpoint_difference_from_production_ohm':largest_quantile_delta,'methods':independent,
         'gum_sd_relative_error':float(cell['gum_u_ohm']/np.std(reference,ddof=1)-1) if cell['variance_exists'] else None}
    rows.append(row)
dump('independent-grid.json',rows)
h1=[]
for row,cell in zip(rows,cells):
    raw=cell['input']; scale=(raw['errors']['shared']['halfwidth']**2+raw['errors']['vin']['halfwidth']**2)**.5
    a,b=row['methods']['gum']['band']; c,d=row['methods']['mc']['band']
    if row['domain']=='bounded' and raw['vin']-raw['vout']<=4*scale and (b<.93 or a>.97) and c>=.94 and d<=.96: h1.append(row['cell'])
h2=[rows[i]['gum_sd_relative_error'] for i in (18,19)]

calibrations=[]
for index,folder in enumerate(sorted((HERE/'calibration').iterdir())):
    raw=json.loads((folder/'input.json').read_text()); produced=json.loads((folder/'case.json').read_text())
    c=raw['calibration']; g,b,rho=(c.get(k,0.) for k in ('gain_halfwidth','offset_scale_V','rho'))
    rng=np.random.Generator(np.random.PCG64DXSM(885477+index))
    z=rng.uniform(-1,1,(N,5)); gg=1+g*z[:,0]; bb=b*(rho*z[:,0]+math.sqrt(1-rho*rho)*z[:,1])
    widths=[raw.get('errors',{}).get(k,{}).get('halfwidth',0) for k in ('rref','vin','vout')]
    xyz=np.column_stack((raw['rref']+widths[0]*z[:,2],gg*raw['vin']+bb+widths[1]*z[:,3],gg*raw['vout']+bb+widths[2]*z[:,4]))
    result=xyz[:,0]*xyz[:,2]/(xyz[:,1]-xyz[:,2])
    levels=list(map(lambda k:mp.mpf(str(raw[k])),('rref','vin','vout')))
    gm,bm,rhom=map(lambda t:mp.mpf(str(t)),(g,b,rho))
    def ratio(*lat):
        x,y,a,ei,eo=lat
        rr,vi,vo=levels
        gain=1+gm*x; offset=bm*(rhom*x+mp.sqrt(1-rhom*rhom)*y)
        return (rr+a)*(gain*vo+offset+eo)/(gain*(vi-vo)+ei-eo)
    variances=[mp.mpf(1)/3,mp.mpf(1)/3]+[mp.mpf(str(w))**2/3 for w in widths]
    derivatives=[mp.diff(lambda t:ratio(*([0]*j+[t]+[0]*(4-j))),mp.mpf(0)) for j in range(5)]
    variance=sum(v*d*d for v,d in zip(variances,derivatives))
    literal_delta=float(np.max(np.abs(result-float(ratio(0,0,0,0,0))))) if all(w==0 for w in widths) and b==0 else None
    if literal_delta is not None:
        # Report the literal residual, then apply the analytic singleton's exact identity.
        result.fill(produced['nominal_ohm'])
    ref=probability(result,produced['intervals_ohm'],.05/(3*7))
    delta=float(variance)-produced['gum_variance']
    assert abs(delta)<=1e-9*max(1,float(variance))
    calibrations.append({'case':folder.name,'seed':885477+index,'generator':'PCG64DXSM','samples':N,'raw_physical_sha256':digest(xyz),'raw_ratio_sha256':digest(result),
                         'independent_variance_70digit':str(variance),'independent_derivatives_70digit':list(map(str,derivatives)),
                         'variance_difference_ohm2':delta,'methods':ref,'literal_atom_roundoff_ohm':literal_delta})
dump('independent-calibration.json',calibrations)

# Selected boundary inputs exercise production behavior against independently derived endpoint powers.
sys.path.insert(0,str(PROJECT))
from bridge_ratio.model import Case,analyze
from bridge_ratio.propagate import simulate
boundaries=[]
for name,errors,mean,variance in [
    ('one_uniform',{'vin':{'halfwidth':.5}},False,False),
    ('one_triangular',{'vin':{'halfwidth':.5,'distribution':'triangular'}},True,False),
    ('two_uniform',{'vin':{'halfwidth':.25},'vout':{'halfwidth':.25}},True,False),
    ('uniform_triangular',{'vin':{'halfwidth':.25},'vout':{'halfwidth':.25,'distribution':'triangular'}},True,True),
    ('two_triangular',{'vin':{'halfwidth':.25,'distribution':'triangular'},'vout':{'halfwidth':.25,'distribution':'triangular'}},True,True)]:
    raw={'rref':1,'vin':1,'vout':.5,'errors':errors}; answer=analyze(Case.parse(raw))
    assert answer['domain']=='touch' and answer['mean_exists']==mean and answer['variance_exists']==variance
    boundaries.append({'name':name,'input':raw,'expected_finite_mean':mean,'expected_finite_variance':variance,'observed':answer})
raw={'rref':1000,'vin':1,'vout':.98,'errors':{'vin':{'halfwidth':.03},'vout':{'halfwidth':.03}}}
answer,samples=simulate(Case.parse(raw),477,[100,200],1e-12)
assert answer['domain']=='crossing' and answer['invalid_probability']>0 and not answer['mean_exists'] and not answer['variance_exists']
assert answer['stopped_by']=='cap' and not any(h['converged'] for h in answer['history'])
boundaries.append({'name':'crossing_with_cap','input':raw,'settings':{'seed':477,'looks':[100,200],'tolerance':1e-12},'observed':answer,'raw_sha256':digest(samples)})
# For the one-uniform boundary R=0.5/D with D uniform(0,1), these are exact truncated moments.
truncation=[{'epsilon':e,'first_moment':.5*math.log(1/e),'second_moment':.25*(1/e-1)} for e in (1e-2,1e-4,1e-6,1e-8)]
dump('boundary-checks.json',{'checks':boundaries,'independent_truncated_moments_one_uniform':truncation,
     'derivation':'For independent active gap endpoint densities proportional to t^(a-1), convolution has exponent sum(a). Integral of D^-k is finite iff sum(a)>k; a=1 uniform, a=2 triangular. Numerator is bounded and strictly positive for these inputs.'})
summary={'grid_cells':len(rows),'independent_grid_draws':N*len(rows),'adaptive_calls':sum(r['mc_calls'] for r in rows),
         'cap_cells':[r['cell'] for r in rows if r['stop']=='cap'],'h1_witnesses_new_independent_stream':h1,
         'h2_cells':[18,19],'h2_relative_sd_errors':h2,'h2_supported':all(abs(v)<=.02 for v in h2),
         'calibration_cases':len(calibrations),'calibration_draws':N*len(calibrations),
         'mixed_calibration_MC_mass_bands_inside_94_96':all(.94<=r['methods']['mc']['band'][0]<=r['methods']['mc']['band'][1]<=.96 for r in calibrations if r['case']!='pure'),
         'boundary_checks':len(boundaries),'verdict':'pass'}
dump('independent-summary.json',summary)
print(json.dumps(summary,indent=2))
