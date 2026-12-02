"""Compare greedy boundary relaxation against the 288 archived greedy and exact scores."""
import csv
from fractions import Fraction
from pathlib import Path
import sys

from benchmark import waveform
from step_budget import solve

source = Path(__file__).parent / 'evidence' / 'raw.csv'
with source.open() as stream:
    rows = list(csv.DictReader(stream))
output = csv.writer(sys.stdout, lineterminator='\n')
output.writerow(('family', 'n', 'k', 'seed', 'greedy_sse', 'refined_sse', 'optimal_sse', 'candidates'))
for row in rows:
    n, k, seed = (int(row[key]) for key in ('n', 'k', 'seed'))
    fit = solve(waveform(row['family'], n, seed), k, 'refine')
    assert Fraction(row['exact_sse']) <= fit.sse <= Fraction(row['greedy_sse'])
    output.writerow((row['family'], n, k, seed, row['greedy_sse'], fit.sse, row['exact_sse'], fit.candidates))
