"""Original CPU MAC solver with matched divergence/gradient and solid topology."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, label
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from .score import canonical, score_hash, envelope, validate_score

NUMERICAL_VERSION = 'mac-rk2-bounded-maccormack-1'


@dataclass(frozen=True)
class Config:
    nx: int = 320
    ny: int = 180
    dye_scale: int = 3
    fps: int = 24
    time_scale: float = .38
    viscosity: float = .000016
    drag: float = .085
    cfl: float = .75

    def __post_init__(self):
        if self.nx < 16 or self.ny < 12 or self.nx > 768 or self.ny > 432:
            raise ValueError('Flow grid must be 16..768 by 12..432.')
        if self.dye_scale not in (1,2,3,4):
            raise ValueError('dye_scale must be one of 1,2,3,4.')
        if self.fps != 24 or not 0 < self.time_scale <= 1:
            raise ValueError('Use fps=24 and 0 < time_scale <= 1.')
        if self.viscosity < 0 or self.drag < 0 or not 0 < self.cfl <= 1:
            raise ValueError('Viscosity/drag must be nonnegative; CFL must be in (0,1].')


class Fluid:
    def __init__(self, config: Config, score: dict):
        self.cfg = config
        self.score = validate_score(score)
        self.frame = 0
        self.h = 1.0 / config.ny
        self.width = config.nx / config.ny
        ny,nx,s = config.ny,config.nx,config.dye_scale
        self.u = np.zeros((ny,nx+1), dtype=np.float64)
        self.v = np.zeros((ny+1,nx), dtype=np.float64)
        self.p = np.zeros((ny,nx), dtype=np.float64)
        self.dye = np.zeros((2,ny*s,nx*s), dtype=np.float32)
        yu,xu = np.indices(self.u.shape)
        yv,xv = np.indices(self.v.shape)
        yd,xd = np.indices(self.dye.shape[1:])
        self.ux,self.uy = xu*self.h,(yu+.5)*self.h
        self.vx,self.vy = (xv+.5)*self.h,yv*self.h
        self.dx,self.dy = (xd+.5)*self.h/s,(yd+.5)*self.h/s
        self.gap = None
        self.last_metrics = {}
        self.set_geometry(0.0)

    def geometry_mask(self, gap):
        ny,nx = self.cfg.ny,self.cfg.nx
        y,x = np.indices((ny,nx))
        x = (x+.5)/nx
        y = (y+.5)/ny
        kind = self.score['direction']
        if kind == 'seam':
            geometry = self.score['geometry']
            solid = (np.abs(x-geometry['gate_x']) < max(geometry['gate_width']*.5, .52/nx)) & (np.abs(y-.5) >= gap*.5)
        elif kind == 'curtain':
            solid = (np.abs(y-.33-.45*x) < .018) & (x>.45) & (x<.8)
        elif kind == 'reef':
            solid = ((x-.5)*self.width)**2 + (y-.5)**2 < .12**2
        else:
            solid = ((np.abs(y-.49) < .012) & (x>.2) & (x<.8))
        return ~solid

    def set_geometry(self, gap):
        if self.gap == gap:
            return
        self.gap = float(gap)
        self.fluid = self.geometry_mask(gap)
        ny,nx = self.fluid.shape
        self.open_u = np.zeros_like(self.u,dtype=bool)
        self.open_v = np.zeros_like(self.v,dtype=bool)
        self.open_u[:,1:-1] = self.fluid[:,:-1] & self.fluid[:,1:]
        self.open_v[1:-1,:] = self.fluid[:-1,:] & self.fluid[1:,:]
        self.dye_fluid = np.repeat(np.repeat(self.fluid,self.cfg.dye_scale,axis=0),self.cfg.dye_scale,axis=1)
        self.enforce_boundaries()
        self.dye[:,~self.dye_fluid] = 0
        self.p[~self.fluid] = 0
        ids = np.full((ny,nx),-1,dtype=np.int32)
        ids[self.fluid] = np.arange(np.count_nonzero(self.fluid))
        n = int(self.fluid.sum())
        rows,cols,data = [],[],[]
        diag = np.zeros(n,dtype=np.float64)
        for first,second in ((ids[:,:-1],ids[:,1:]),(ids[:-1,:],ids[1:,:])):
            ok = (first>=0)&(second>=0)
            a,b = first[ok],second[ok]
            rows.extend((a,b)); cols.extend((b,a))
            data.extend((-np.ones(a.size),-np.ones(a.size)))
            np.add.at(diag,a,1); np.add.at(diag,b,1)
        rows.append(np.arange(n)); cols.append(np.arange(n)); data.append(diag)
        matrix = coo_matrix((np.concatenate(data)/self.h**2,
                            (np.concatenate(rows),np.concatenate(cols))),shape=(n,n)).tocsc()
        components,count = label(self.fluid)
        anchors = [int(ids[np.argwhere(components==k)[0][0],np.argwhere(components==k)[0][1]])
                   for k in range(1,count+1)]
        self.free_pressure = np.ones(n,dtype=bool)
        self.free_pressure[anchors] = False
        self.pressure_solver = splu(matrix[self.free_pressure,:][:,self.free_pressure])
        self.components = count

    def enforce_boundaries(self):
        self.u[~self.open_u] = 0.0
        self.v[~self.open_v] = 0.0

    def divergence(self):
        return (np.diff(self.u,axis=1)+np.diff(self.v,axis=0))/self.h

    def project(self, dt):
        self.enforce_boundaries()
        div = self.divergence()
        before = float(np.sqrt(np.mean(div[self.fluid]**2)))
        rhs = -div[self.fluid]/dt
        values = np.zeros(rhs.size)
        values[self.free_pressure] = self.pressure_solver.solve(rhs[self.free_pressure])
        self.p[:] = 0
        self.p[self.fluid] = values
        self.u[:,1:-1] -= dt*np.diff(self.p,axis=1)/self.h
        self.v[1:-1,:] -= dt*np.diff(self.p,axis=0)/self.h
        self.enforce_boundaries()
        after = self.divergence()[self.fluid]
        return before, float(np.sqrt(np.mean(after**2))), float(np.max(np.abs(after)))

    def sample_velocity(self,x,y,u=None,v=None):
        u = self.u if u is None else u
        v = self.v if v is None else v
        a = map_coordinates(u,[y/self.h-.5,x/self.h],order=1,mode='nearest',prefilter=False)
        b = map_coordinates(v,[y/self.h,x/self.h-.5],order=1,mode='nearest',prefilter=False)
        return a,b

    def backtrace(self,x,y,dt,u=None,v=None):
        a,b = self.sample_velocity(x,y,u,v)
        ma,mb = self.sample_velocity(x-.5*dt*a,y-.5*dt*b,u,v)
        bx = np.clip(x-dt*ma,0,self.width-1e-10)
        by = np.clip(y-dt*mb,0,1-1e-10)
        ix = np.minimum((bx/self.h).astype(np.int32),self.cfg.nx-1)
        iy = np.minimum((by/self.h).astype(np.int32),self.cfg.ny-1)
        blocked = ~self.fluid[iy,ix]
        bx[blocked],by[blocked] = x[blocked],y[blocked]
        return bx,by

    def advect_velocity(self,dt):
        u,v = self.u,self.v
        bx,by = self.backtrace(self.ux,self.uy,dt,u,v)
        un = map_coordinates(u,[by/self.h-.5,bx/self.h],order=1,mode='nearest',prefilter=False)
        bx,by = self.backtrace(self.vx,self.vy,dt,u,v)
        vn = map_coordinates(v,[by/self.h,bx/self.h-.5],order=1,mode='nearest',prefilter=False)
        self.u,self.v = un,vn
        alpha = self.cfg.viscosity*dt/self.h**2
        if alpha > .24:
            raise RuntimeError('Viscosity timestep exceeds explicit stability bound.')
        for a in (self.u,self.v):
            lap = np.zeros_like(a)
            lap[1:-1,1:-1] = (a[1:-1,:-2]+a[1:-1,2:]+a[:-2,1:-1]+a[2:,1:-1]-4*a[1:-1,1:-1])
            a += alpha*lap
        self.enforce_boundaries()

    def apply_forces(self,t,dt):
        for e in self.score['forces']:
            env = envelope(t,e['start'],e['end'],e.get('ramp',2))
            if env == 0:
                continue
            cx,cy,r = e['x']*self.width,e['y'],e['radius']
            phase = e.get('phase',0)
            strength = e['strength']*env*(.93+.07*np.sin(t*.37+phase))
            for a,x,y,axis in ((self.u,self.ux,self.uy,0),(self.v,self.vx,self.vy,1)):
                dx,dy = x-cx,y-cy
                g = np.exp(-(dx*dx+dy*dy)/(2*r*r))
                if e['kind']=='vortex':
                    f = (-dy if axis==0 else dx)/r*g
                else:
                    f = g*(np.cos(e['angle']) if axis==0 else np.sin(e['angle']))
                a += dt*strength*f
        drag = self.cfg.drag if t<48 else .20
        self.u *= np.exp(-drag*dt)
        self.v *= np.exp(-drag*dt)

    def advect_dye(self,dt):
        bx,by = self.backtrace(self.dx,self.dy,dt)
        fx,fy = self.backtrace(self.dx,self.dy,-dt)
        scale = self.cfg.dye_scale/self.h
        cx,cy = bx*scale-.5,by*scale-.5
        rx,ry = fx*scale-.5,fy*scale-.5
        maxy,maxx = self.dye.shape[1]-1,self.dye.shape[2]-1
        x0 = np.clip(np.floor(cx).astype(np.int32),0,maxx)
        y0 = np.clip(np.floor(cy).astype(np.int32),0,maxy)
        x1,y1 = np.minimum(x0+1,maxx),np.minimum(y0+1,maxy)
        for k in range(2):
            old = self.dye[k]
            forward = map_coordinates(old,[cy,cx],order=1,mode='nearest',prefilter=False)
            backward = map_coordinates(forward,[ry,rx],order=1,mode='nearest',prefilter=False)
            corrected = forward+.5*(old-backward)
            lo = np.minimum(np.minimum(old[y0,x0],old[y0,x1]),np.minimum(old[y1,x0],old[y1,x1]))
            hi = np.maximum(np.maximum(old[y0,x0],old[y0,x1]),np.maximum(old[y1,x0],old[y1,x1]))
            self.dye[k] = np.clip(corrected,lo,hi)
        self.dye[:,~self.dye_fluid] = 0

    def inject(self,t,dt):
        for e in self.score['emitters']:
            env = envelope(t,e['start'],e['end'],e.get('ramp',2))
            if env == 0:
                continue
            theta = 2*np.pi*t/e['period']+e['phase']
            cx = (e['x']+e['orbit_x']*np.cos(theta))*self.width
            cy = e['y']+e['orbit_y']*np.sin(theta)
            x,y = self.dx-cx,self.dy-cy
            rx,ry = e['radius_x']*self.width,e['radius_y']
            g = np.exp(-.5*((x/rx)**2+(y/ry)**2))
            # A bristled source is advected by the solver; it is not a render warp.
            bristles = .46+.54*np.cos(y/(ry*.25)+theta*.8)**2
            self.dye[e['colour']] += (dt*e['rate']*env*g*bristles).astype(np.float32)
        decay = self.score['material']['dye_decay'] if t<48 else self.score['material']['afterimage_decay']
        self.dye *= np.float32(np.exp(-dt*decay))
        np.clip(self.dye,0,4,out=self.dye)
        self.dye[:,~self.dye_fluid] = 0

    def step(self):
        t = self.frame/self.cfg.fps
        gap = self.score['apertures'][0]['gap']
        for change in self.score['apertures']:
            if change['frame'] <= self.frame:
                gap = change['gap']
        self.set_geometry(gap)
        dt_frame = self.cfg.time_scale/self.cfg.fps
        maxv = max(float(np.max(np.abs(self.u))),float(np.max(np.abs(self.v))),1e-12)
        needed = max(maxv*dt_frame/(self.h*self.cfg.cfl),
                     self.cfg.viscosity*dt_frame/(.23*self.h*self.h))
        steps = max(1,int(np.ceil(needed)))
        if steps > 64:
            raise RuntimeError('CFL demanded more than 64 substeps; score is too energetic.')
        dt = dt_frame/steps
        largest_before=largest_after=largest_linf=0.0
        for sub in range(steps):
            st = t+(sub+.5)/steps/self.cfg.fps
            self.advect_velocity(dt)
            self.apply_forces(st,dt)
            before,after,linf = self.project(dt)
            largest_before=max(largest_before,before)
            largest_after=max(largest_after,after)
            largest_linf=max(largest_linf,linf)
            self.advect_dye(dt)
            self.inject(st,dt)
        self.frame += 1
        if not all(np.isfinite(a).all() for a in (self.u,self.v,self.p,self.dye)):
            raise FloatingPointError(f'Nonfinite fluid state at frame {self.frame}.')
        self.last_metrics = {
            'frame':self.frame,'seconds':self.frame/self.cfg.fps,'gap':self.gap,'substeps':steps,
            'divergence_before_rms':largest_before,'divergence_after_rms':largest_after,
            'divergence_after_linf':largest_linf,
            'closed_face_max':max(float(np.max(np.abs(self.u[~self.open_u]))),float(np.max(np.abs(self.v[~self.open_v])))),
            'speed_max':max(float(np.max(np.abs(self.u))),float(np.max(np.abs(self.v)))),
            'dye_min':float(self.dye.min()),'dye_max':float(self.dye.max()),
            'dye_mass':float(self.dye.sum())*(self.h/self.cfg.dye_scale)**2,
            'energy':float((self.u**2).mean()+(self.v**2).mean())*.5,
            'fluid_components':self.components,
            'blue_right_fraction':float(self.dye[0,:,self.dye.shape[2]//2:].sum()/max(float(self.dye[0].sum()),1e-12)),
            'ochre_left_fraction':float(self.dye[1,:,:self.dye.shape[2]//2].sum()/max(float(self.dye[1].sum()),1e-12))}
        return self.last_metrics

    def state_hash(self):
        h = hashlib.sha256()
        h.update(NUMERICAL_VERSION.encode())
        h.update(str(self.frame).encode())
        h.update(canonical(self.score).encode())
        h.update(json.dumps(asdict(self.cfg),sort_keys=True).encode())
        for a in (self.u,self.v,self.p,self.dye):
            h.update(a.dtype.str.encode()); h.update(str(a.shape).encode()); h.update(a.tobytes())
        return h.hexdigest()

    def save(self,path):
        path = Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        metadata = {'version':NUMERICAL_VERSION,'config':asdict(self.cfg),'score':self.score,
                    'frame':self.frame,'gap':self.gap,'score_hash':score_hash(self.score),
                    'state_hash':self.state_hash()}
        temporary = path.with_name(path.stem+'.pending.npz')
        np.savez_compressed(temporary,u=self.u,v=self.v,p=self.p,dye=self.dye,
                            metadata=np.array(json.dumps(metadata,ensure_ascii=False)))
        temporary.replace(path)

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as z:
            metadata=json.loads(str(z['metadata']))
            if metadata['version'] != NUMERICAL_VERSION:
                raise ValueError('Checkpoint numerical version does not match this solver.')
            if metadata['score_hash'] != score_hash(metadata['score']):
                raise ValueError('Checkpoint score hash mismatch.')
            obj=cls(Config(**metadata['config']),metadata['score'])
            obj.set_geometry(metadata['gap'])
            for name in ('u','v','p','dye'):
                value=z[name]
                if value.shape != getattr(obj,name).shape or not np.isfinite(value).all():
                    raise ValueError(f'Invalid checkpoint field {name}.')
                setattr(obj,name,value.copy())
            obj.frame=metadata['frame']
        if obj.state_hash()!=metadata['state_hash']:
            raise ValueError('Checkpoint state checksum mismatch.')
        return obj
