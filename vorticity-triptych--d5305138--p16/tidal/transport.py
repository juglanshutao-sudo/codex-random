"""Conservative finite-volume passive scalar transport, without mass rescaling.

MC reconstructed upwind fluxes are limited against donor-cell fluxes using
multidimensional cell gain/loss budgets, then advanced with SSP RK2.
"""
import numpy as np


def fine_faces(sim):
    """RT0 subdivision: each fine divergence equals its coarse-cell divergence."""
    s=sim.cfg.dye_scale;ny,nx=sim.cfg.ny,sim.cfg.nx
    u=np.empty((ny,nx*s+1));v=np.empty((ny*s+1,nx))
    for k in range(s):
        f=k/s
        u[:,k:-1:s]=(1-f)*sim.u[:,:-1]+f*sim.u[:,1:]
        v[k:-1:s]=(1-f)*sim.v[:-1,:]+f*sim.v[1:,:]
    u[:,-1]=sim.u[:,-1];v[-1,:]=sim.v[-1,:]
    u=np.repeat(u,s,axis=0);v=np.repeat(v,s,axis=1)
    mask=sim.dye_fluid
    u[:,1:-1]*=mask[:,:-1]&mask[:,1:]
    v[1:-1]*=mask[:-1]&mask[1:]
    u[:,0]=u[:,-1]=0.;v[0]=v[-1]=0.
    return u,v


def rt0_sample(sim,x,y,u=None,v=None):
    u=sim.u if u is None else u;v=sim.v if v is None else v
    xx=np.clip(x/sim.h,0,sim.cfg.nx-1e-12)
    yy=np.clip(y/sim.h,0,sim.cfg.ny-1e-12)
    ix=np.floor(xx).astype(np.intp);iy=np.floor(yy).astype(np.intp)
    rx=xx-ix;ry=yy-iy
    return ((1-rx)*u[iy,ix]+rx*u[iy,ix+1],
            (1-ry)*v[iy,ix]+ry*v[iy+1,ix])


def _mc(a,b):
    return np.where(a*b>0,np.sign(a)*np.minimum(np.minimum(2*np.abs(a),2*np.abs(b)),.5*np.abs(a+b)),0.)


def _euler(q,u,v,mask,ratio):
    # Neumann reconstruction at walls; one stored face flux is shared by both cells.
    left=np.concatenate((q[:,:1],q[:,:-1]),axis=1)
    right=np.concatenate((q[:,1:],q[:,-1:]),axis=1)
    up=np.concatenate((q[:1],q[:-1]),axis=0)
    down=np.concatenate((q[1:],q[-1:]),axis=0)
    left=np.where(np.concatenate((mask[:,:1],mask[:,:-1]),axis=1),left,q)
    right=np.where(np.concatenate((mask[:,1:],mask[:,-1:]),axis=1),right,q)
    up=np.where(np.concatenate((mask[:1],mask[:-1]),axis=0),up,q)
    down=np.where(np.concatenate((mask[1:],mask[-1:]),axis=0),down,q)
    sx=_mc(q-left,right-q);sy=_mc(q-up,down-q)
    ux=u[:,1:-1];vy=v[1:-1]
    fx=np.zeros_like(u);fy=np.zeros_like(v)
    fx[:,1:-1]=ratio*ux*np.where(ux>=0,q[:,:-1],q[:,1:])
    fy[1:-1]=ratio*vy*np.where(vy>=0,q[:-1],q[1:])
    low=q-np.diff(fx,axis=1)-np.diff(fy,axis=0)
    ax=np.zeros_like(u);ay=np.zeros_like(v)
    ax[:,1:-1]=.5*ratio*ux*np.where(ux>=0,sx[:,:-1],-sx[:,1:])
    ay[1:-1]=.5*ratio*vy*np.where(vy>=0,sy[:-1],-sy[1:])
    # Joint multidimensional budgets; limiting individual directions alone is insufficient.
    lo=np.minimum.reduce((q,low,left,right,up,down))
    hi=np.maximum.reduce((q,low,left,right,up,down))
    gains=np.maximum(ax[:,:-1],0)+np.maximum(-ax[:,1:],0)+np.maximum(ay[:-1],0)+np.maximum(-ay[1:],0)
    losses=np.maximum(-ax[:,:-1],0)+np.maximum(ax[:,1:],0)+np.maximum(-ay[:-1],0)+np.maximum(ay[1:],0)
    rp=np.minimum(1,np.divide(np.maximum(hi-low,0),gains,out=np.ones_like(q),where=gains>0))
    rm=np.minimum(1,np.divide(np.maximum(low-lo,0),losses,out=np.ones_like(q),where=losses>0))
    ax[:,1:-1]*=np.where(ax[:,1:-1]>=0,np.minimum(rm[:,:-1],rp[:,1:]),np.minimum(rp[:,:-1],rm[:,1:]))
    ay[1:-1]*=np.where(ay[1:-1]>=0,np.minimum(rm[:-1],rp[1:]),np.minimum(rp[:-1],rm[1:]))
    return low-np.diff(ax,axis=1)-np.diff(ay,axis=0)


def advect_fct(q,u,v,mask,h,dt,cfl=.8):
    """Return scalar and work statistics; no transport clipping or normalization."""
    if not np.isfinite(dt) or dt<0 or not 0<cfl<=1 or not h>0:
        raise ValueError('Transport requires nonnegative finite dt, h>0 and CFL in (0,1].')
    if q.dtype!=np.float64:
        raise ValueError('Conservative transport requires float64 cell averages.')
    if q.shape!=mask.shape or u.shape!=(q.shape[0],q.shape[1]+1) or v.shape!=(q.shape[0]+1,q.shape[1]):
        raise ValueError('Incompatible scalar and staggered face shapes.')
    outgoing=(np.maximum(u[:,1:],0)+np.maximum(-u[:,:-1],0)+np.maximum(v[1:],0)+np.maximum(-v[:-1],0))
    full_courant=float(outgoing.max())*dt/h
    n=max(1,int(np.ceil(full_courant/cfl)))
    if n>256:
        raise ValueError('Scalar transport requires more than 256 subcycles.')
    if full_courant==0:
        return q.copy(),{'subcycles':1,'outgoing_cfl':0.}
    ratio=dt/(n*h)
    out=q
    for _ in range(n):
        first=_euler(out,u,v,mask,ratio)
        second=_euler(first,u,v,mask,ratio)
        out=.5*(out+second)
    return out,{'subcycles':n,'outgoing_cfl':full_courant/n}
