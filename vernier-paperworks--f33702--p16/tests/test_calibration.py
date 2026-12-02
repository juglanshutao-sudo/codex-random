"""Gauge-aware inference against an independent three-plane vertex oracle."""
from fractions import Fraction as F
from itertools import combinations
import json
import random
import unittest
from model import Kit
from calibration import measured_interval
from test_workflow import cli, ROOT


def det(r, s, t):
    return (r[0]*(s[1]*t[2]-s[2]*t[1]) - r[1]*(s[0]*t[2]-s[2]*t[0])
            + r[2]*(s[0]*t[1]-s[1]*t[0]))


def vertex_oracle(k, marks, tol, a, b, uncertainty):
    # Ax <= C in variables displacement, fixed magnification, moving magnification.
    lo, hi = (a-uncertainty)/50, (a+uncertainty)/50
    faces = [(0,-1,0,-lo), (0,1,0,hi), (-1,0,0,0), (1,-k.travel,0,0)]
    if b is None:
        faces.extend([(0,1,-1,0), (0,-1,1,0)])
    else:
        faces.extend([(0,0,-1,-(b-uncertainty)/50), (0,0,1,(b+uncertainty)/50)])
    for j,m in marks:
        v = k.slider_offset(j)
        faces.extend([(1,-m*k.pitch,v,tol), (-1,m*k.pitch,-v,tol)])
    vertices = []
    for rows in combinations(faces,3):
        denom = det(*rows)
        if not denom:
            continue
        def coordinate(index):
            return F(det(*(tuple(row[3] if i==index else row[i] for i in range(3))
                           for row in rows)), denom)
        x,a,b = (coordinate(i) for i in range(3))
        if all(i*x+j*a+l*b<=d for i,j,l,d in faces):
            vertices.append(x)
    return [min(vertices),max(vertices)] if vertices else []


class PrintCalibration(unittest.TestCase):
    def test_half_phase_separate_sheets_and_shared_gauge(self):
        k = Kit('direct', F(5), 10, 18)
        marks = [(6,9),(7,10)]
        def measured(a,b):
            return measured_interval(k, marks, F(1,4), F(a), F(b) if b else None, F(0))['interval_mm']
        self.assertEqual(measured(50,None), [F('18.25')]*2)
        self.assertEqual(measured(49,None), [F('17.88'),F('17.89')])
        self.assertEqual(measured(50,'50.5'), [F('17.935'), F('17.98')])
        self.assertEqual(measured(50,'49.5'), [])

    def test_closed_projection_with_independent_oracle_and_witnesses(self):
        rng = random.Random(761)
        for direction in ('direct','retrograde'):
            k = Kit(direction,F(3),5,4)
            for case in range(24):
                marks = [(rng.randrange(6),rng.randint(k.first,k.last)) for _ in range(1+case%3)]
                a,b = F(rng.randint(48,52)), F(rng.randint(48,52)) if case%2 else None
                uncertainty,tol = F(case%3,4), F(case%5,3)
                result = measured_interval(k, marks, tol, a,b,uncertainty)
                self.assertEqual(result['interval_mm'], vertex_oracle(k,marks,tol,a,b,uncertainty))
                for point in result['endpoint_witnesses']:
                    x,ma,sl = (point[key] for key in ('physical_mm','main_factor','slider_factor'))
                    self.assertLessEqual(abs(ma*50-a),uncertainty)
                    if b is None: self.assertEqual(sl,ma)
                    else: self.assertLessEqual(abs(sl*50-b),uncertainty)
                    self.assertTrue(0 <= x <= k.travel*ma)
                    self.assertTrue(all(abs(x+joff*sl-m*k.pitch*ma)<=tol
                                        for j,m in marks for joff in [k.slider_offset(j)]))

    def test_calibration_cli_and_invalid_inputs(self):
        lesson = ROOT/'examples/lesson.json'
        result = json.loads(cli('calibrate',lesson,'--main-gauge','50','--slider-gauge','50.5',
                                '--mark','6:9','--mark','7:10').stdout)
        self.assertEqual(result['interval_mm'], ['3587/200','899/50'])
        for flags in [('--main-gauge','0','--mark','6:9'), ('--main-gauge','50','--mark','7'),
                      ('--main-gauge','50','--gauge-error','51','--mark','6:9')]:
            self.assertEqual(cli('calibrate',lesson,*flags,ok=False).returncode,2)
