"""Replay the independent V1 padding counterexample on the current version."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decay import analyze
from examples import response

original = list(response(noise=.014))
for pad in (0, 4000):
    r, _ = analyze(original + [0.]*pad, 8000)
    fit = r['fits']['T20']
    print('zeros', pad, 'tail_power', r['tail_mean_square_fs'],
          'T20', fit['seconds'], 'reasons', fit['reasons'])
