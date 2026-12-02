"""Original event score. Events are external forces/sources, never target frames."""
from __future__ import annotations
import hashlib
import json
import numpy as np


def canonical(score):
    return json.dumps(score, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def score_hash(score):
    return hashlib.sha256(canonical(score).encode()).hexdigest()


def make_score(seed=1139, direction='seam'):
    rng = np.random.default_rng(seed)
    phase = float(rng.uniform(-0.12, 0.12))
    score = {
        'schema': 'tidal-score-1', 'title': '潮痕三联 / TIDEMARKS',
        'seed': int(seed), 'duration': 72, 'fps': 24, 'direction': direction,
        'chapters': [
            {'name': '分离', 'english': 'SEPARATION', 'start': 0, 'end': 24},
            {'name': '交换', 'english': 'EXCHANGE', 'start': 24, 'end': 48},
            {'name': '余韵', 'english': 'AFTERIMAGE', 'start': 48, 'end': 72}],
        'geometry': {'kind': direction, 'gate_x': .5, 'gate_width': .018},
        'apertures': [{'frame': 0, 'gap': 0.0}] +
            [{'frame': 576 + k * 12, 'gap': .065 * (k + 1)} for k in range(8)],
        'forces': [
            {'kind': 'vortex', 'start': 0, 'end': 24, 'x': .305, 'y': .46,
             'radius': .19, 'strength': .071, 'ramp': 3.0, 'phase': phase},
            {'kind': 'vortex', 'start': 0, 'end': 24, 'x': .695, 'y': .54,
             'radius': .19, 'strength': .064, 'ramp': 3.0, 'phase': -phase},
            {'kind': 'vortex', 'start': 21, 'end': 45, 'x': .50, 'y': .50,
             'radius': .26, 'strength': .085, 'ramp': 3.0, 'phase': .0},
            {'kind': 'jet', 'start': 24, 'end': 39, 'x': .48, 'y': .43,
             'radius': .16, 'strength': .026, 'angle': -.3, 'ramp': 4.0},
            {'kind': 'jet', 'start': 28, 'end': 43, 'x': .53, 'y': .59,
             'radius': .15, 'strength': .026, 'angle': 2.84, 'ramp': 4.0}],
        'emitters': [
            {'start': 0, 'end': 22, 'colour': 0, 'x': .285, 'y': .36,
             'orbit_x': .048, 'orbit_y': .075, 'period': 16, 'phase': phase,
             'radius_x': .018, 'radius_y': .049, 'rate': 1.10, 'ramp': 1.2},
            {'start': 0, 'end': 22, 'colour': 1, 'x': .715, 'y': .64,
             'orbit_x': .048, 'orbit_y': .075, 'period': 17, 'phase': 3.14159-phase,
             'radius_x': .018, 'radius_y': .049, 'rate': 1.10, 'ramp': 1.2},
            {'start': 25, 'end': 43, 'colour': 0, 'x': .395, 'y': .39,
             'orbit_x': .026, 'orbit_y': .052, 'period': 13, 'phase': .4,
             'radius_x': .015, 'radius_y': .035, 'rate': .88, 'ramp': 3},
            {'start': 25, 'end': 43, 'colour': 1, 'x': .605, 'y': .61,
             'orbit_x': .026, 'orbit_y': .052, 'period': 13, 'phase': 3.54,
             'radius_x': .015, 'radius_y': .035, 'rate': .88, 'ramp': 3}],
        'material': {'name': 'mineral-on-bone', 'paper_seed': int(seed + 900),
                     'dye_decay': .012, 'afterimage_decay': .075},
        'print_seconds': [20.0, 42.0, 63.0],
        'notes': 'Original force/source choreography. The gate opens by clearing cells; no moving-wall displacement model.'}
    if direction == 'curtain':
        score['forces'] = [
            {'kind': 'jet','start':0,'end':55,'x':.4,'y':.5,'radius':.28,'strength':.052,'angle':.75,'ramp':2},
            {'kind':'vortex','start':2,'end':60,'x':.63,'y':.49,'radius':.2,'strength':-.065,'ramp':4}]
        for i, e in enumerate(score['emitters']):
            e.update(x=.23 + .13*(i % 2), y=.25+.1*i, orbit_x=.012, orbit_y=.05,
                     radius_x=.009, radius_y=.18, period=31, rate=.8)
    elif direction == 'reef':
        score['forces'] = [
            {'kind':'vortex','start':0,'end':56,'x':.5,'y':.5,'radius':.34,'strength':.085,'ramp':2}]
        for i,e in enumerate(score['emitters']):
            e.update(x=.5, y=.5, orbit_x=.205, orbit_y=.34, period=24,
                     phase=i*1.570796, radius_x=.015, radius_y=.022, rate=1.4)
    elif direction == 'night':
        score['forces'] = [
            {'kind':'jet','start':0,'end':56,'x':.35,'y':.31,'radius':.21,'strength':.06,'angle':0,'ramp':2},
            {'kind':'jet','start':0,'end':56,'x':.65,'y':.68,'radius':.21,'strength':.06,'angle':3.14159,'ramp':2}]
        for i,e in enumerate(score['emitters']):
            e.update(x=.19 if i%2==0 else .81, y=.3 if i%2==0 else .7,
                     orbit_x=.0, orbit_y=.045, radius_x=.012, radius_y=.045,
                     period=9, rate=1.1)
    elif direction != 'seam':
        raise ValueError('Unknown direction; choose seam, curtain, reef or night.')
    return validate_score(score)


def envelope(t, start, end, ramp=2.0):
    if not start <= t < end:
        return 0.0
    edge = min(1.0, (t-start)/max(ramp, 1e-8), (end-t)/max(ramp, 1e-8))
    return float(np.sin(edge*np.pi*.5)**2)


def validate_score(score):
    if score.get('schema') != 'tidal-score-1':
        raise ValueError('Recipe schema must be tidal-score-1.')
    if score.get('fps') != 24 or score.get('duration') != 72:
        raise ValueError('This edition requires 72 seconds at 24 fps; use preview settings for smaller renders.')
    if score.get('direction') not in ('seam','curtain','reef','night'):
        raise ValueError('Unknown recipe direction.')
    geometry = score.get('geometry', {})
    if geometry.get('kind') != score['direction']:
        raise ValueError('geometry.kind must match the selected direction.')
    if not 0.15 <= geometry.get('gate_x', 0) <= 0.85 or not 0 < geometry.get('gate_width', 0) <= .2:
        raise ValueError('Gate x must be in [0.15,0.85] and width in (0,0.2].')
    last_frame = -1
    for change in score.get('apertures', []):
        if not isinstance(change['frame'], int) or change['frame'] <= last_frame or not 0 <= change['frame'] < 1728 or not 0 <= change['gap'] <= 1:
            raise ValueError('Aperture events need increasing integer frames and gaps in [0,1].')
        last_frame = change['frame']
    if not score.get('apertures') or score['apertures'][0]['frame'] != 0:
        raise ValueError('Aperture schedule must begin at frame zero.')
    for collection in ('forces','emitters'):
        if not isinstance(score.get(collection), list):
            raise ValueError(f'Recipe needs a {collection} list.')
        for e in score[collection]:
            if not 0 <= e['start'] < e['end'] <= 72:
                raise ValueError('Event times must satisfy 0 <= start < end <= 72.')
            if not all(np.isfinite(v) for v in e.values() if isinstance(v,(float,int))):
                raise ValueError('All numerical event parameters must be finite.')
    for e in score['forces']:
        if e.get('kind') not in ('vortex','jet') or not e.get('radius',0)>0:
            raise ValueError('Forces need kind vortex/jet and a positive radius.')
    for e in score['emitters']:
        if e.get('colour') not in (0,1) or not all(e.get(key,0)>0 for key in ('radius_x','radius_y','period')) or e.get('rate',-1)<0:
            raise ValueError('Emitters need colour 0/1, positive radii/period, and nonnegative rate.')
    prints=score.get('print_seconds',[])
    if len(prints)!=3 or not all(24*i<=t<24*(i+1) for i,t in enumerate(prints)):
        raise ValueError('Choose exactly one print time within each 24-second chapter.')
    return score
