"""Versioned full-state envelope; strict legacy migration and geometry validation."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import numpy as np
from .score import canonical, score_hash, validate_score

FORMAT='tidal-checkpoint-2'
GEOMETRY_VERSION='cell-centre-mask-end-of-step-1'
LEGACY_VERSION='mac-rk2-bounded-maccormack-1'
LEGACY_CONFIG_KEYS={'nx','ny','dye_scale','fps','time_scale','viscosity','drag','cfl'}


def expected_gap(score,frame):
    if type(frame) is not int or not 0<=frame<=score['duration']*score['fps']:
        raise ValueError('Checkpoint frame must be an integer within the score.')
    if frame==0:
        return 0.0
    gap=score['apertures'][0]['gap']
    for event in score['apertures']:
        if event['frame']<=frame-1:
            gap=event['gap']
    return float(gap)


def _arrays_hash(hasher,arrays):
    for a in arrays:
        hasher.update(a.dtype.str.encode())
        hasher.update(str(a.shape).encode())
        hasher.update(a.tobytes())


def geometry_hash(sim):
    h=hashlib.sha256(GEOMETRY_VERSION.encode())
    _arrays_hash(h,(sim.fluid,sim.open_u,sim.open_v,sim.dye_fluid))
    return h.hexdigest()


def header(sim):
    from .core import NUMERICAL_VERSION
    return {'format':FORMAT,'version':NUMERICAL_VERSION,
            'geometry_version':GEOMETRY_VERSION,'config':asdict(sim.cfg),
            'score':sim.score,'score_hash':score_hash(sim.score),'frame':sim.frame,
            'gap':sim.gap,'geometry_sha256':geometry_hash(sim)}


def state_hash(sim):
    h=hashlib.sha256(canonical(header(sim)).encode())
    _arrays_hash(h,(sim.u,sim.v,sim.p,sim.dye))
    return h.hexdigest()


def legacy_hash(sim,config):
    h=hashlib.sha256()
    h.update(LEGACY_VERSION.encode());h.update(str(sim.frame).encode())
    h.update(canonical(sim.score).encode())
    h.update(json.dumps(config,sort_keys=True).encode())
    _arrays_hash(h,(sim.u,sim.v,sim.p,sim.dye))
    return h.hexdigest()


def validate_state(sim):
    validate_score(sim.score)
    sim.cfg.__post_init__()
    if not isinstance(sim.gap,(int,float)) or not np.isfinite(sim.gap) or sim.gap!=expected_gap(sim.score,sim.frame):
        raise ValueError('Checkpoint aperture disagrees with score/end-of-step geometry.')
    expected=sim.geometry_mask(sim.gap)
    u=np.zeros_like(sim.open_u);v=np.zeros_like(sim.open_v)
    u[:,1:-1]=expected[:,:-1]&expected[:,1:]
    v[1:-1]=expected[:-1,:]&expected[1:,:]
    dye=np.repeat(np.repeat(expected,sim.cfg.dye_scale,axis=0),sim.cfg.dye_scale,axis=1)
    if not all(np.array_equal(a,b) for a,b in ((sim.fluid,expected),(sim.open_u,u),(sim.open_v,v),(sim.dye_fluid,dye))):
        raise ValueError('Checkpoint geometry masks disagree with score/aperture.')
    ny,nx,s=sim.cfg.ny,sim.cfg.nx,sim.cfg.dye_scale
    dtype=getattr(sim.cfg,'dye_dtype','float32')
    for name,shape,kind in (('u',(ny,nx+1),'float64'),('v',(ny+1,nx),'float64'),('p',(ny,nx),'float64'),('dye',(2,ny*s,nx*s),dtype)):
        value=getattr(sim,name)
        if value.shape!=shape or value.dtype!=np.dtype(kind) or not np.isfinite(value).all():
            raise ValueError(f'Invalid checkpoint field {name}: shape/dtype/finiteness.')
    if np.any(sim.u[~u]!=0) or np.any(sim.v[~v]!=0):
        raise ValueError('Checkpoint closed boundary faces contain nonzero velocity.')
    if np.any(sim.p[~expected]!=0) or np.any(sim.dye[:,~dye]!=0):
        raise ValueError('Checkpoint solid geometry contains pressure or dye.')
    if sim.dye.min() < -1e-12 or sim.dye.max()>4+1e-12:
        raise ValueError('Checkpoint dye is outside supported [0,4] bounds.')


def save(sim,path):
    validate_state(sim)
    metadata=header(sim);metadata['state_hash']=state_hash(sim)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.stem+'.pending.npz')
    np.savez_compressed(temporary,u=sim.u,v=sim.v,p=sim.p,dye=sim.dye,
                        metadata=np.array(json.dumps(metadata,ensure_ascii=False)))
    temporary.replace(path)


def load(cls,path):
    from .core import Config,NUMERICAL_VERSION
    with np.load(path,allow_pickle=False) as z:
        metadata=json.loads(str(z['metadata']))
        fmt=metadata.get('format','tidal-checkpoint-1')
        if fmt not in ('tidal-checkpoint-1',FORMAT):
            raise ValueError('Unsupported checkpoint format; explicit migration required.')
        legacy=fmt=='tidal-checkpoint-1'
        version=metadata['version']
        if version not in ((LEGACY_VERSION,) if legacy else (LEGACY_VERSION,NUMERICAL_VERSION)):
            raise ValueError('Checkpoint numerical version does not match this solver.')
        if legacy and set(metadata['config'])!=LEGACY_CONFIG_KEYS:
            raise ValueError('Legacy checkpoint config is not the supported original schema.')
        if metadata['score_hash']!=score_hash(metadata['score']):
            raise ValueError('Checkpoint score hash mismatch.')
        # Validate the untrusted gap before constructing any geometry from it.
        frame=metadata['frame'];gap=metadata['gap']
        if not isinstance(gap,(int,float)) or not np.isfinite(gap) or gap!=expected_gap(metadata['score'],frame):
            raise ValueError('Checkpoint aperture disagrees with score/end-of-step geometry.')
        obj=cls(Config(**metadata['config']),metadata['score'])
        obj.set_geometry(gap)
        for name in ('u','v','p','dye'):
            value=z[name]
            if value.shape!=getattr(obj,name).shape or value.dtype!=getattr(obj,name).dtype or not np.isfinite(value).all():
                raise ValueError(f'Invalid checkpoint field {name}.')
            setattr(obj,name,value.copy())
        obj.frame=frame
    validate_state(obj)
    if legacy:
        verified=legacy_hash(obj,metadata['config'])
    else:
        expected=header(obj)
        if set(metadata)!=set(expected)|{'state_hash'}:
            raise ValueError('Checkpoint envelope fields do not match its format.')
        if any(metadata.get(key)!=value for key,value in expected.items() if key not in ('version','config')):
            raise ValueError('Checkpoint geometry/configuration envelope mismatch.')
        if version==LEGACY_VERSION and any(getattr(obj.cfg,k)!=v for k,v in {'dye_dtype':'float32','dye_scheme':'bounded-maccormack','scalar_velocity':'bilinear','transport_cfl':.8}.items()):
            raise ValueError('Old numerical version cannot declare a new scalar algorithm.')
        raw_header={k:v for k,v in metadata.items() if k!='state_hash'}
        h=hashlib.sha256(canonical(raw_header).encode())
        _arrays_hash(h,(obj.u,obj.v,obj.p,obj.dye));verified=h.hexdigest()
    if verified!=metadata['state_hash']:
        raise ValueError('Checkpoint state checksum mismatch.')
    obj.checkpoint_origin={'loaded_format':fmt,'written_format':FORMAT,'migrated':legacy or version!=NUMERICAL_VERSION,
                           'numerical_version_from':version,'numerical_version_to':NUMERICAL_VERSION,
                           'original_state_sha256':metadata['state_hash']}
    return obj
