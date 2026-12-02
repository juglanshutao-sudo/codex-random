"""Fixed step RATTLE and acceleration-level projected RK4."""
from collections import Counter
import numpy as np


OUTER = 1/(2-2**(1/3))
WEIGHTS = (OUTER,1-2*OUTER,OUTER)


class Stop(ValueError):
    """A classified model/solver boundary."""


class Work:
    def __init__(self,rig):
        self.rig = rig
        self.count = Counter({name:0 for name in ('force','constraint','jacobian','solve','newton')})

    def force(self,t):
        self.count['force'] += 1
        return self.rig.force(t)

    def jac(self,q):
        self.count['jacobian'] += 1
        return self.rig.jac(q)

    def solve(self,matrix,rhs):
        self.count['solve'] += 1
        try:
            return np.linalg.solve(matrix,rhs)
        except np.linalg.LinAlgError as exc:
            raise Stop('singular_linear_system') from exc

    def project_position(self,q,old_normal=None):
        for iteration in range(self.rig.max_iterations+1):
            self.count['constraint'] += 1
            rods = self.rig.rods(q)
            lengths = np.linalg.norm(rods,axis=1)
            diff = lengths-self.rig.lengths
            if np.max(np.abs(diff)) <= self.rig.tolerance:
                return q
            if iteration == self.rig.max_iterations:
                raise Stop('newton_limit')
            jac = self.jac(q)
            normal = self.rig.inv_mass[:,None]*jac.T if old_normal is None else old_normal
            rhs = .5*diff*(lengths+self.rig.lengths)
            self.count['newton'] += 1
            q = q-normal@self.solve(jac@normal,rhs)

    def project_velocity(self,q,v):
        jac = self.jac(q)
        normal = self.rig.inv_mass[:,None]*jac.T
        return v-normal@self.solve(jac@normal,jac@v)

    def rattle(self,t,q,v,h):
        mass_inv = self.rig.inv_mass
        half = v+.5*h*mass_inv*self.force(t)
        trial = q+h*half
        next_q = self.project_position(trial,mass_inv[:,None]*self.jac(q).T)
        end = half+(next_q-trial)/h+.5*h*mass_inv*self.force(t+h)
        return next_q,self.project_velocity(next_q,end)

    def rhs(self,t,state):
        q,v = state[:4],state[4:]
        jac = self.jac(q)
        normal = self.rig.inv_mass[:,None]*jac.T
        free = self.rig.inv_mass*self.force(t)
        speeds = np.array([v[:2],v[2:]-v[:2],v[2:]])
        multipliers = self.solve(jac@normal,-np.sum(speeds**2,axis=1)-jac@free)
        return np.r_[v,free+normal@multipliers]

    def rk4(self,t,q,v,h):
        state = np.r_[q,v]
        k1 = self.rhs(t,state)
        k2 = self.rhs(t+h/2,state+h*k1/2)
        k3 = self.rhs(t+h/2,state+h*k2/2)
        k4 = self.rhs(t+h,state+h*k3)
        raw = state+h*(k1+2*k2+2*k3+k4)/6
        next_q = self.project_position(raw[:4])
        return next_q,self.project_velocity(next_q,raw[4:])


def checked_geometry(rig,q,v,counts):
    if not np.all(np.isfinite(np.r_[q,v])):
        raise Stop('nonfinite_state')
    orientation = rig.orientation(q)
    if abs(orientation)<=1e-10:
        raise Stop('assembly_tangency')
    if orientation*rig.sign<0:
        raise Stop('assembly_switch')
    jac = rig.jac(q)
    counts['diagnostic_jacobians'] += 1
    condition = np.linalg.cond((jac*rig.inv_mass)@jac.T)
    if condition >= 1/np.finfo(float).eps:
        raise Stop('cartesian_rank_loss')
    return orientation,jac,condition


def simulate(rig,method,initial=None,*,backward=False,audit=False):
    if method not in ('rattle','rk4','triple'):
        raise ValueError('unknown method')
    if backward and initial is None:
        raise ValueError('a backward run requires a terminal state')
    work = Work(rig)
    rows = []
    weights = WEIGHTS if method=='triple' else (1.,)
    step = work.rk4 if method=='rk4' else work.rattle
    dt = rig.duration/rig.steps*(-1 if backward else 1)
    origin = rig.duration if backward else 0
    drive_work = 0.
    counts = Counter()
    attempted = origin
    substage = 0
    def initialization_solve(matrix,rhs):
        counts['initialization_solves'] += 1
        return np.linalg.solve(matrix,rhs)

    try:
        q,v = rig.initial(solve=initialization_solve) if initial is None else initial
        initial_energy = rig.energy(q,v)
        last_power = 0.
        for index in range(rig.steps+1):
            t = origin+index*dt
            before = work.count['newton']
            if index:
                clock = origin+(index-1)*dt
                for substage,weight in enumerate(weights,1):
                    h = weight*dt
                    attempted = clock+h
                    counts['substeps_attempted'] += 1
                    q,v = step(clock,q,v,h)
                    geometry = checked_geometry(rig,q,v,counts)
                    counts['substeps_completed'] += 1
                    clock = attempted
            else:
                geometry = checked_geometry(rig,q,v,counts)
            orientation,jac,condition = geometry
            rods = rig.rods(q)
            lengths = np.linalg.norm(rods,axis=1)
            power = rig.drive*np.sin(rig.frequency*t)*v[2]
            if index:
                drive_work += dt*(power+last_power)/2
            last_power = power
            energy = rig.energy(q,v)
            rows.append(dict(time=t,**dict(zip(('bx','by','cx','cy','vbx','vby','vcx','vcy'),np.r_[q,v])),
                             length_m=max(abs(lengths-rig.lengths)), radial_m_s=max(abs(jac@v)/lengths),
                             energy_J=energy,work_J=drive_work,balance_J=energy-initial_energy-drive_work,
                             orientation=orientation,branch=rig.sign,gram_cond=condition,
                             newton=work.count['newton']-before))
        error = ''
    except (ValueError,FloatingPointError,np.linalg.LinAlgError) as exc:
        error = str(exc)
    extra = {}
    if audit or method=='triple' or backward:
        extra = {key:counts[key] for key in ('initialization_solves','substeps_attempted','substeps_completed')}
        extra.update(failed_substage=substage if error else None,
                     failure_macro_endpoint=t if error and substage else None)
    return rows,dict(**extra,method=method,status='failed' if error else 'ok',reason=error,
                     failure_time=(t if substage and method!='triple' else attempted) if error else None,accepted_steps=max(0,len(rows)-1),
                     **work.count,diagnostic_jacobians=counts['diagnostic_jacobians'],diagnostic_lengths=len(rows),
                     cost=sum(work.count[k] for k in ('force','constraint','jacobian','solve')))
