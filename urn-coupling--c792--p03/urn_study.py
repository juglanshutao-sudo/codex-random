"""Deterministic paired simulation. Each block archives its joint counts."""
from bisect import bisect_right
import csv
from fractions import Fraction
import gzip
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import tempfile

from urn_model import couplings, describe


def save_json(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')


def block_seed(seed, name, block):
    key = json.dumps([seed,name,block], ensure_ascii=False, separators=(',',':')).encode('utf8')
    return int.from_bytes(hashlib.sha256(key).digest(), 'big')


def run_case(case, draws, replicates, seed, writer):
    tables = couplings(case)
    flats = {name:list(itertools.chain.from_iterable(table)) for name,table in tables.items()}
    total = math.lcm(*(w.denominator for masses in flats.values() for w in masses))
    cutoffs = {name:list(itertools.accumulate(int(w*total) for w in masses))
               for name,masses in flats.items()}
    scores = [x-y for x in case.payoff for y in case.payoff]
    truth = describe(case)
    target = Fraction(truth['methods']['independent']['mean'])
    means = {name:[] for name in tables}
    agreements = dict.fromkeys(tables, 0)
    for block in range(replicates):
        rng = random.Random(block_seed(seed,case.name,block))
        tickets = [rng.randrange(total) for _ in range(draws)]
        for name,limits in cutoffs.items():
            counts = [0]*len(limits)
            for ticket in tickets:
                counts[bisect_right(limits,ticket)] += 1
            mean = sum(n*s for n,s in zip(counts,scores)) / draws
            matches = sum(counts[::len(case.labels)+1])
            writer.writerow([case.name,block,name,draws,str(mean),matches,' '.join(map(str,counts))])
            means[name].append(mean)
            agreements[name] += matches

    reference_sq = [(m-target)**2 for m in means['independent']]
    for name,observations in means.items():
        theoretical = Fraction(truth['methods'][name]['variance']) / draws
        differences = [(m-target)**2-ref for m,ref in zip(observations,reference_sq)]
        delta = statistics.mean(differences)
        radius = 1.96 * math.sqrt(float(statistics.variance(differences)/replicates))
        truth['methods'][name].update(
            theoretical_batch_variance=str(theoretical),
            observed_mean=float(statistics.mean(observations)),
            observed_batch_variance=float(statistics.variance(observations)),
            observed_agreement=agreements[name]/(draws*replicates),
            paired_mse_diff=float(delta),
            paired_mse_diff_ci95=[float(delta)-radius, float(delta)+radius],
        )
    return truth


def hypotheses(results):
    def metric(case, method, field='variance'):
        return Fraction(results[case]['methods'][method][field])
    c = 'high-overlap'
    h1 = 4*metric(c,'maximal') <= metric(c,'independent')
    c = 'middle-common'
    h2 = (2*metric(c,'maximal') >= 3*metric(c,'independent')
          and metric(c,'maximal','agreement') == Fraction(1,5))
    h3 = all(metric(c,'payoff-cdf') <= metric(c,other)
             for c,row in results.items() for other in row['methods'])
    return dict(H1=h1,H2=h2,H3=h3)


def experiment(cases, out, draws, replicates, seed, registered):
    if draws < 1 or replicates < 2:
        raise ValueError('draws must be positive and replicates must be at least 2')
    if out.exists():
        raise ValueError(f'output already exists: {out}')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/'study'
        stage.mkdir()
        raw = stage/'blocks.csv.gz'
        with raw.open('wb') as fh, gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf8',newline='') as stream:
                writer = csv.writer(stream,lineterminator='\n')
                writer.writerow(['case','block','method','draws','mean','matches','counts'])
                results = {c.name:run_case(c,draws,replicates,seed,writer) for c in cases}
        checks = hypotheses(results) if registered else {}
        save_json(stage/'summary.json', {'hypotheses':checks,'cases':results})
        manifest = dict(schema=1, registered_fixtures=registered, seed=seed, draws=draws,
                        replicates=replicates, cases=[c.export() for c in cases],
                        raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest())
        save_json(stage/'manifest.json',manifest)
        stage.rename(out)
    return checks
