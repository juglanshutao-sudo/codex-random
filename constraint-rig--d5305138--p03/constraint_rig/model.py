"""Four-bar input, geometry and point forces (SI)."""
from dataclasses import dataclass, field
import math
import numpy as np
from .chart import chart


@dataclass
class Rig:
    anchor: tuple = (0., 0.)
    pivot: tuple = (1.4, 0.)
    lengths: tuple = (.6, 1.15, 1.)
    masses: tuple = (1., 1.6)
    angle: float = .8
    speed: float = .4
    sign: int = 1
    gravity: float = 9.81
    drive: float = 0.
    frequency: float = 3.
    duration: float = .4
    steps: int = 40
    tolerance: float = 1e-12
    max_iterations: int = 15

    def __post_init__(self):
        for name,size in [('anchor',2),('pivot',2),('lengths',3),('masses',2)]:
            arr = np.asarray(getattr(self,name),dtype=float)
            if arr.shape != (size,) or not np.isfinite(arr).all():
                raise ValueError(f'{name} must have {size} finite entries')
            setattr(self,name,tuple(arr))
        if min(*self.lengths,*self.masses) <= 0 or self.anchor == self.pivot:
            raise ValueError('positive masses/lengths and distinct anchors required')
        for name in ('angle','speed','gravity','drive','frequency','duration','tolerance'):
            if not math.isfinite(getattr(self,name)):
                raise ValueError(f'{name} must be finite')
        if self.sign not in (-1,1) or min(self.duration,self.tolerance) <= 0:
            raise ValueError('sign must be ±1; duration and tolerance must be positive')
        for name in ('steps','max_iterations'):
            value = getattr(self,name)
            if type(value) is not int or value < 1:
                raise ValueError(f'{name} must be a positive integer')
        self.mass = np.repeat(self.masses,2)
        self.inv_mass = 1/self.mass

    def initial(self, *, solve=None):
        q, tangent, _ = chart(self.anchor,self.pivot,self.lengths,self.angle,self.sign,solve=solve)
        return q,tangent*self.speed

    def force(self,t):
        return np.array([0,-self.gravity*self.masses[0],self.drive*math.sin(self.frequency*t),
                         -self.gravity*self.masses[1]])

    def rods(self,q):
        return np.array([q[:2]-self.anchor,q[2:]-q[:2],q[2:]-self.pivot])

    def jac(self,q):
        a,b,c = self.rods(q)
        return np.array([[*a,0,0],[*-b,*b],[0,0,*c]])

    def orientation(self,q):
        axis = np.asarray(self.pivot)-q[:2]
        link = q[2:]-q[:2]
        scale = np.linalg.norm(axis)*self.lengths[1]
        return (axis[0]*link[1]-axis[1]*link[0])/scale if scale else 0.

    def energy(self,q,v):
        return .5*(self.mass*v)@v + self.gravity*(self.masses@q[1::2])
