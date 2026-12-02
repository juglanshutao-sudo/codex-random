"""Independent angular chart for a four-bar with point masses."""
import numpy as np
from scipy.integrate import solve_ivp


def chart(anchor, pivot, lengths, angle, sign, *, solve=None):
    if solve is None:
        solve = np.linalg.solve
    a, b, c = lengths
    radial = a * np.array([np.cos(angle), np.sin(angle)])
    crank = np.asarray(anchor) + radial
    axis = np.asarray(pivot) - crank
    distance = np.linalg.norm(axis)
    if distance == 0:
        raise ValueError("coincident circle centers")
    axis /= distance
    along = (distance**2 + b*b - c*c)/(2*distance)
    height2 = (b-along)*(b+along)
    if height2 < 0:
        raise ValueError("infeasible circle intersection")
    if height2 <= (1e-10*b)**2:
        raise ValueError("tangent circle intersection")
    joint = crank + along*axis + sign*np.sqrt(height2)*np.array([-axis[1],axis[0]])
    link, rocker = joint-crank, joint-pivot
    normals = np.stack([link,rocker])
    crank_d = np.array([-radial[1],radial[0]])
    joint_d = solve(normals,[link@crank_d,0])
    delta = joint_d-crank_d
    joint_dd = solve(normals,[-link@radial-delta@delta,-joint_d@joint_d])
    return np.r_[crank,joint], np.r_[crank_d,joint_d], np.r_[-radial,joint_dd]


def reference(anchor, pivot, lengths, masses, angle, speed, sign, force, times,
              rtol=2e-12, atol=2e-14):
    mass = np.repeat(masses, 2)
    calls = 0
    def rhs(t, state):
        nonlocal calls
        calls += 1
        if calls > 4000:
            raise ValueError("reference RHS budget exhausted (4000)")
        _, tangent, curve = chart(anchor,pivot,lengths,state[0],sign)
        accel = tangent @ (force(t)-mass*curve*state[1]**2) / (tangent @ (mass*tangent))
        return [state[1],accel]
    sol = solve_ivp(rhs,(0,times[-1]),[angle,speed],method="DOP853",t_eval=times,
                    rtol=rtol,atol=atol)
    if not sol.success:
        raise ValueError("reference integration: "+sol.message)
    result = []
    for theta, omega in sol.y.T:
        q, tangent, _ = chart(anchor,pivot,lengths,theta,sign)
        result.append(np.r_[q,tangent*omega])
    return np.array(result)
