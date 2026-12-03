"""Rigid cluster gap review. All distances are millimetres, arrays frame-major."""
from dataclasses import dataclass
from itertools import combinations

import ezc3d
import numpy as np


class FitError(ValueError):
    pass


@dataclass
class Trial:
    xyz: np.ndarray
    labels: list
    first: int
    hz: float


def read_trial(path):
    obj = ezc3d.c3d(str(path))
    group = obj['parameters']['POINT']
    unit = group['UNITS']['value'][0].strip().lower()
    scale = {'mm': 1., 'cm': 10., 'm': 1000.}.get(unit)
    if scale is None:
        raise ValueError(f'Unknown POINT:UNITS {unit!r}')
    xyz = obj['data']['points'][:3].transpose(2,1,0).copy() * scale
    residual = obj['data']['meta_points']['residuals'][0].T
    xyz[~np.isfinite(residual) | (residual < 0) | ~np.isfinite(xyz).all(axis=2)] = np.nan
    labels = list(group['LABELS']['value'])
    i = 2
    while f'LABELS{i}' in group:
        labels.extend(group[f'LABELS{i}']['value'])
        i += 1
    labels = [s.strip() for s in labels[:xyz.shape[1]]]
    if len(labels) != xyz.shape[1] or len(set(labels)) != len(labels) or any(not s or '\t' in s or '\n' in s for s in labels):
        raise ValueError('Require one unique nonempty label per marker')
    hz = float(group['RATE']['value'][0])
    if not np.isfinite(hz) or hz <= 0:
        raise ValueError('Invalid point rate')
    return Trial(xyz, labels, int(obj['header']['points']['first_frame']), hz)


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)


def geometry(x):
    s = np.linalg.svd(x-x.mean(0),compute_uv=False)
    if s[0] <= 1e-10 or s[1]/s[0] < .03:
        raise FitError('collinear')


def transform(src, dst):
    geometry(src)
    geometry(dst)
    a, b = src.mean(0), dst.mean(0)
    u, _, vt = np.linalg.svd((src-a).T @ (dst-b))
    sign = np.sign(np.linalg.det(u @ vt))
    rotation = (u * [1., 1., sign]) @ vt
    return rotation, b-a @ rotation


class Rig:
    def __init__(self, xyz, target, donors, calibration):
        self.target = target
        self.donors = np.array(donors)
        self.xyz = xyz
        self.calibration = calibration
        if len(donors) < 3 or len(set(donors)) != len(donors) or target in donors:
            raise ValueError('Choose at least three distinct donors, excluding the target')
        a,b = calibration
        if not (0 <= a < b <= len(xyz)):
            raise ValueError('Calibration outside file')
        columns = [*donors, target]
        aligned = []
        for obs in xyz[a:b, columns]:
            if not np.isfinite(obs).all():
                continue
            ref = aligned[0][:-1] if aligned else obs[:-1]
            try:
                r,t = transform(obs[:-1],ref)
            except FitError:
                continue
            aligned.append(obs @ r + t)
        if len(aligned) < 3:
            raise ValueError('Need three complete non-collinear calibration frames')
        model = np.median(aligned,axis=0)
        self.ref, self.point = model[:-1], model[-1]
        self.cache = {}

    def predict(self, frame):
        if frame not in self.cache:
            obs = self.xyz[frame,self.donors]
            keep = np.isfinite(obs).all(axis=1)
            ref, obs = self.ref[keep], obs[keep]
            count = len(obs)
            try:
                if count < 3:
                    raise FitError('few_donors')
                r,t = transform(ref, obs)
                pairs = np.array(list(combinations(range(count),2)))
                def spans(x):
                    return np.linalg.norm(x[pairs[:,0]]-x[pairs[:,1]],axis=1)
                drift = np.abs(spans(ref)-spans(obs)).max()
                self.cache[frame] = self.point @ r + t, count, float(drift), ''
            except FitError as exc:
                self.cache[frame] = None, count, None, str(exc)
        return self.cache[frame]

    def side_errors(self, start, stop):
        target = self.xyz[:,self.target]
        errors = []
        for i in range(max(0,start), min(len(target),stop)):
            if self.calibration[0] <= i < self.calibration[1] or not np.isfinite(target[i]).all():
                continue
            pred,_,_,_ = self.predict(i)
            if pred is not None:
                errors.append(float(np.linalg.norm(pred-target[i])))
        return errors

    def replay(self, start, stop):
        """Compare both estimators on the identical visible slice [start, stop)."""
        target = self.xyz[:,self.target]
        audit = dict(start=start, stop=stop)
        if start < 1 or stop >= len(target):
            return dict(audit, reason='trial_edge')
        if start-1 < self.calibration[1] and stop+1 > self.calibration[0]:
            return dict(audit, reason='calibration_overlap')
        if not np.isfinite(target[start-1:stop+1]).all():
            return dict(audit, reason='target_missing')
        rigid_errors = []
        linear_errors = []
        for i in range(start,stop):
            pred,_,_,reason = self.predict(i)
            if pred is None:
                return dict(audit, reason=reason)
            alpha = (i-start+1)/(stop-start+1)
            linear = (1-alpha)*target[start-1]+alpha*target[stop]
            rigid_errors.append(float(np.linalg.norm(pred-target[i])))
            linear_errors.append(float(np.linalg.norm(linear-target[i])))
        def rmse(values):
            return float(np.sqrt(np.mean(np.square(values))))
        return dict(audit, reason='', n=stop-start, rigid_rmse_mm=rmse(rigid_errors),
                    linear_rmse_mm=rmse(linear_errors))

    def review(self, tol):
        if not np.isfinite(tol) or tol <= 0:
            raise ValueError('Tolerance must be finite and positive')
        result = []
        target = self.xyz[:,self.target]
        for lo,hi in runs(~np.isfinite(target).all(axis=1)):
            lo,hi = int(lo),int(hi)
            reasons = set()
            sides = {}
            errors = []
            for side,start,stop in [('left',lo-15,lo),('right',hi,hi+15)]:
                values = self.side_errors(start,stop)
                p95 = float(np.percentile(values,95)) if values else None
                sides[side] = dict(n=len(values),p95_mm=p95)
                if len(values) < 5:
                    reasons.add(f'{side}_support')
                if p95 is not None and p95 > tol:
                    reasons.add(f'{side}_error')
                errors.extend(values)
            p95 = float(np.percentile(errors,95)) if errors else None
            length = hi-lo
            probes = dict(left=self.replay(lo-1-length,lo-1),right=self.replay(hi+1,hi+1+length))
            frames = []
            for frame in range(lo,hi):
                pred,count,drift,reason = self.predict(frame)
                if reason:
                    reasons.add(reason)
                if drift is not None and drift > tol:
                    reasons.add('donor_drift')
                frames.append((frame,pred,count,drift))
            result.append(dict(lo=lo,hi=hi,n=len(errors),p95=p95,sides=sides,probes=probes,
                               reasons=sorted(reasons),frames=frames))
        return result
