"""Lockstep scalar comparison with an independent, persistent mass ledger."""
from dataclasses import asdict,replace
from pathlib import Path
import hashlib,json,math,time
import numpy as np
from .core import Fluid,Config,NUMERICAL_VERSION
from .score import canonical,score_hash,validate_score
from .checkpoint import expected_gap,validate_state,_arrays_hash
from .transport import fine_faces

PAIR_FORMAT='tidal-pair-checkpoint-1'
METHODS=('bounded-maccormack','fct-mc-ssp2')


def mass(q,area):
    # Row sums + compensated final sum are independent of the flux implementation.
    return np.array([math.fsum(np.sum(channel,axis=1,dtype=np.float64).tolist())*area for channel in q])


def validate_study(study,score):
    if study.get('schema')!='tidal-transport-study-1' or study.get('frames')!=1728 or study.get('fps')!=24:
        raise ValueError('Study requires tidal-transport-study-1, 1728 frames and 24 fps.')
    if study.get('methods')!=list(METHODS) or study.get('dye_dtype')!='float64' or study.get('scalar_velocity')!='rt0':
        raise ValueError('Controlled pair requires both declared methods, float64 and common RT0 velocity.')
    if study.get('score_sha256')!=score_hash(score):
        raise ValueError('Study score hash differs; explicitly update an edited study or use the frozen score.')
    size=study.get('video_size',[])
    if size!=[1920,1080]:
        raise ValueError('This comparison edition exports 1920x1080.')
    if study.get('sample_seconds')!=[1,8,16,23,25,32,40,47,49,56,64,71] or study.get('print_seconds')!=[20,42,63]:
        raise ValueError('Comparison sampling must retain the frozen cross-chapter and print times.')
    return Config(nx=study['nx'],ny=study['ny'],dye_scale=study['dye_scale'],dye_dtype='float64',scalar_velocity='rt0',transport_cfl=study['transport_cfl'])


class Pair:
    def __init__(self,study,score):
        cfg=validate_study(study,validate_score(score))
        self.study=json.loads(canonical(study))
        self.control=Fluid(cfg,score)
        self.conservative=Fluid(replace(cfg,dye_scheme='fct-mc-ssp2'),score)
        self.area=(self.control.h/cfg.dye_scale)**2
        self.flow_chain=hashlib.sha256(b'common projected velocity chain v1').hexdigest()
        self.ledger={method:{'expected':[0.,0.],'deposited':[0.,0.],'decay_sink':[0.,0.],
                            'saturation_sink':[0.,0.],'geometry_sink':[0.,0.],
                            'advection_defect_sum':[0.,0.],'max_abs_residual':[0.,0.],
                            'transport_seconds':0.,'scalar_subcycles':0} for method in METHODS}
        self.max_fine_divergence=0.
        self.max_scalar_cfl=0.
        self.last_rows=[]

    @property
    def frame(self):return self.control.frame

    @property
    def fields(self):return (self.control,self.conservative)

    def _scalar_step(self,flow,t,dt):
        other=self.conservative
        other.u,other.v,other.p=flow.u,flow.v,flow.p
        h=hashlib.sha256(bytes.fromhex(self.flow_chain))
        h.update(np.array([flow.frame,t,dt],dtype=np.float64).tobytes())
        _arrays_hash(h,(flow.u,flow.v));self.flow_chain=h.hexdigest()
        for sim in self.fields:
            ledger=self.ledger[sim.cfg.dye_scheme]
            before=mass(sim.dye,self.area);timer=time.perf_counter()
            sim.advect_dye(dt)
            ledger['transport_seconds']+=time.perf_counter()-timer
            after=mass(sim.dye,self.area)
            ledger['advection_defect_sum']=(np.array(ledger['advection_defect_sum'])+after-before).tolist()
            if sim.cfg.dye_scheme=='fct-mc-ssp2':
                ledger['scalar_subcycles']+=sim.transport_stats['subcycles']
                self.max_scalar_cfl=max(self.max_scalar_cfl,sim.transport_stats['outgoing_cfl'])
            else:ledger['scalar_subcycles']+=1
        # One set of source arrays is applied to both methods at the same flow time.
        deposited=np.zeros(2)
        for colour,delta in flow.source_deposits(t,dt):
            delta[~flow.dye_fluid]=0.
            deposited[colour]+=math.fsum(np.sum(delta,axis=1,dtype=np.float64).tolist())*self.area
            for sim in self.fields:sim.dye[colour]+=delta
        rate=flow.score['material']['dye_decay'] if t<48 else flow.score['material']['afterimage_decay']
        factor=float(np.exp(-dt*rate))
        for sim in self.fields:
            ledger=self.ledger[sim.cfg.dye_scheme]
            expected=np.array(ledger['expected'])+deposited
            ledger['deposited']=(np.array(ledger['deposited'])+deposited).tolist()
            ledger['decay_sink']=(np.array(ledger['decay_sink'])+expected*(1-factor)).tolist()
            expected*=factor
            sim.dye*=factor
            before_clip=mass(sim.dye,self.area)
            np.clip(sim.dye,0,4,out=sim.dye)
            clipped=before_clip-mass(sim.dye,self.area)
            ledger['saturation_sink']=(np.array(ledger['saturation_sink'])+clipped).tolist()
            ledger['expected']=(expected-clipped).tolist()

    def step(self):
        gap=expected_gap(self.control.score,self.frame+1)
        mask=self.control.geometry_mask(gap)
        mask=np.repeat(np.repeat(mask,self.control.cfg.dye_scale,axis=0),self.control.cfg.dye_scale,axis=1)
        for sim in self.fields:
            removed=mass(np.where(mask[None],0.,sim.dye),self.area)
            ledger=self.ledger[sim.cfg.dye_scheme]
            ledger['geometry_sink']=(np.array(ledger['geometry_sink'])+removed).tolist()
            ledger['expected']=(np.array(ledger['expected'])-removed).tolist()
        self.conservative.set_geometry(gap)
        metrics=self.control.step(scalar_step=self._scalar_step)
        self.conservative.frame=self.control.frame
        self.conservative.u,self.conservative.v,self.conservative.p=self.control.u,self.control.v,self.control.p
        rows=[]
        for sim in self.fields:
            if not np.isfinite(sim.dye).all() or sim.dye.min() < -1e-12 or np.any(sim.dye[:,~mask]!=0):
                raise RuntimeError('Invalid dye in the controlled trajectory.')
            ledger=self.ledger[sim.cfg.dye_scheme]
            measured=mass(sim.dye,self.area);expected=np.array(ledger['expected']);residual=measured-expected
            ledger['max_abs_residual']=np.maximum(ledger['max_abs_residual'],np.abs(residual)).tolist()
            row={'frame':self.frame,'seconds':self.frame/24,'method':sim.cfg.dye_scheme,
                 'mass_blue':measured[0],'mass_ochre':measured[1],
                 'expected_blue':expected[0],'expected_ochre':expected[1],
                 'residual_blue':residual[0],'residual_ochre':residual[1],
                 'deposited_blue':ledger['deposited'][0],'deposited_ochre':ledger['deposited'][1],
                 'decay_sink_blue':ledger['decay_sink'][0],'decay_sink_ochre':ledger['decay_sink'][1],
                 'saturation_sink_blue':ledger['saturation_sink'][0],'saturation_sink_ochre':ledger['saturation_sink'][1],
                 'geometry_sink_blue':ledger['geometry_sink'][0],'geometry_sink_ochre':ledger['geometry_sink'][1],
                 'advection_defect_blue':ledger['advection_defect_sum'][0],'advection_defect_ochre':ledger['advection_defect_sum'][1],
                 'transport_seconds':ledger['transport_seconds'],'scalar_subcycles':ledger['scalar_subcycles'],
                 'dye_min':float(sim.dye.min()),'dye_max':float(sim.dye.max()),
                 'projected_divergence_linf':metrics['divergence_after_linf'],'closed_face_max':metrics['closed_face_max']}
            rows.append(row)
        if self.frame%24==0:
            u,v=fine_faces(self.control);hh=self.control.h/self.control.cfg.dye_scale
            div=(np.diff(u,axis=1)+np.diff(v,axis=0))/hh
            self.max_fine_divergence=max(self.max_fine_divergence,float(abs(div[mask]).max()))
        if self.frame%288==0:
            for sim,row in zip(self.fields,rows):
                long=sim.dye.astype(np.longdouble).sum(axis=(1,2))*np.longdouble(self.area)
                assert np.max(abs(long-np.array([row['mass_blue'],row['mass_ochre']])))<1e-14
        self.last_rows=rows
        return rows

    def metadata(self):
        return {'format':PAIR_FORMAT,'numerical_version':NUMERICAL_VERSION,'study':self.study,
                'score':self.control.score,'frame':self.frame,'gap':self.control.gap,
                'flow_chain':self.flow_chain,'ledger':self.ledger,
                'max_fine_divergence':self.max_fine_divergence,'max_scalar_cfl':self.max_scalar_cfl,
                'control_state':self.control.state_hash(),'conservative_state':self.conservative.state_hash()}

    def state_hash(self):
        h=hashlib.sha256(canonical(self.metadata()).encode())
        _arrays_hash(h,(self.control.u,self.control.v,self.control.p,self.control.dye,self.conservative.dye))
        return h.hexdigest()

    def physical_hash(self):
        # Runtime timing observations must not be confused with the reproducible physical state.
        return hashlib.sha256((self.control.state_hash()+self.conservative.state_hash()).encode()).hexdigest()

    def save(self,path):
        for sim in self.fields:validate_state(sim)
        if not all(np.array_equal(getattr(self.control,k),getattr(self.conservative,k)) for k in ('u','v','p')):
            raise ValueError('Pair velocities/pressure must be the same evolved field.')
        meta=self.metadata();meta['pair_sha256']=self.state_hash()
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_name(path.stem+'.pending.npz')
        np.savez_compressed(temp,u=self.control.u,v=self.control.v,p=self.control.p,
                            control_dye=self.control.dye,conservative_dye=self.conservative.dye,
                            metadata=np.array(json.dumps(meta,ensure_ascii=False)))
        temp.replace(path)

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as z:
            meta=json.loads(str(z['metadata']))
            if meta.get('format')!=PAIR_FORMAT or meta.get('numerical_version')!=NUMERICAL_VERSION:
                raise ValueError('Unsupported pair checkpoint format/numerical version.')
            arrays=[z[k].copy() for k in ('u','v','p','control_dye','conservative_dye')]
        recorded=meta.pop('pair_sha256')
        h=hashlib.sha256(canonical(meta).encode());_arrays_hash(h,arrays)
        if h.hexdigest()!=recorded:
            raise ValueError('Pair checkpoint complete-envelope checksum mismatch.')
        obj=cls(meta['study'],meta['score'])
        if meta['gap']!=expected_gap(meta['score'],meta['frame']):
            raise ValueError('Pair aperture disagrees with end-of-step geometry.')
        for sim,dye in zip(obj.fields,arrays[3:]):
            sim.set_geometry(meta['gap']);sim.frame=meta['frame']
            sim.u,sim.v,sim.p=arrays[:3];sim.dye=dye
            validate_state(sim)
        for key in ('flow_chain','ledger','max_fine_divergence','max_scalar_cfl'):setattr(obj,key,meta[key])
        if obj.metadata()!=meta or obj.state_hash()!=recorded:
            raise ValueError('Pair checkpoint physical identity/ledger mismatch.')
        return obj


def structure(sim):
    out=[];area=(sim.h/sim.cfg.dye_scale)**2
    for q in sim.dye:
        m=float(q.sum())*area
        gx,gy=np.gradient(q,sim.h/sim.cfg.dye_scale)
        cx=float((q*sim.dx).sum()*area/max(m,1e-30));cy=float((q*sim.dy).sum()*area/max(m,1e-30))
        variance=float((q*((sim.dx-cx)**2+(sim.dy-cy)**2)).sum()*area/max(m,1e-30))
        out.append({'mass':m,'peak':float(q.max()),'area_above_0_25':float((q>.25).sum()*area),
                    'variation_per_mass':float(np.hypot(gx,gy).sum()*area/max(m,1e-30)),
                    'gradient_energy_per_mass':float((gx*gx+gy*gy).sum()*area/max(m,1e-30)),
                    'centroid':[cx,cy],'radial_second_moment':variance})
    return out
