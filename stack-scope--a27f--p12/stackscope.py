"""One-dimensional dimensional tolerance analysis, with exact design bounds."""
import argparse
import csv
import json
import math
import random
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from exact_yield import exact_probability


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError(f'{field} requires a decimal number')
    try:
        d = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f'{field} requires a decimal number') from exc
    if not d.is_finite() or abs(d.as_tuple().exponent) > 300 or len(d.as_tuple().digits) > 180:
        raise ValueError(f'{field} exceeds supported decimal precision')
    return Fraction(d)


def decimal_text(x):
    """Exactly format a terminating rational without decimal-context rounding."""
    if x.denominator == 1:
        return str(x.numerator)
    den = x.denominator
    twos = fives = 0
    while den % 2 == 0:
        den //= 2
        twos += 1
    while den % 5 == 0:
        den //= 5
        fives += 1
    if den != 1:
        return str(x)
    places = max(twos, fives)
    digits = str(abs(x.numerator) * 2**(places-twos) * 5**(places-fives)).zfill(places+1)
    sign = '-' if x < 0 else ''
    return f'{sign}{digits[:-places]}.{digits[-places:]}'


@dataclass(frozen=True)
class Part:
    name: str
    nominal: Fraction
    lo: Fraction
    hi: Fraction
    c: Fraction
    law: str
    mode: Fraction

    def moments(self):
        width = self.hi-self.lo
        if self.law == 'uniform':
            return self.lo + width/2, width**2/12
        m = self.mode-self.lo
        return self.lo + (width+m)/3, (width**2-width*m+m**2)/18


@dataclass(frozen=True)
class Model:
    name: str
    unit: str
    offset: Fraction
    acceptance: tuple
    parts: tuple


def label(raw, key):
    value = raw.get(key)
    if not isinstance(value,str) or not value.strip():
        raise ValueError(f'{key} requires a nonempty string')
    return value


def parse_model(raw):
    if not isinstance(raw,dict):
        raise ValueError('model must be an object')
    bounds = raw.get('acceptance')
    entries = raw.get('components')
    if not isinstance(bounds,list) or len(bounds) != 2:
        raise ValueError('acceptance requires two inclusive limits')
    acceptance = tuple(number(v,'acceptance') for v in bounds)
    if acceptance[0] > acceptance[1]:
        raise ValueError('acceptance limits are reversed')
    if not isinstance(entries,list) or not entries:
        raise ValueError('components requires a nonempty list')
    parts = []
    names = set()
    for item in entries:
        if not isinstance(item,dict):
            raise ValueError('component must be an object')
        name = label(item,'name')
        if name in names:
            raise ValueError(f'duplicate component {name}')
        names.add(name)
        nominal = number(item.get('nominal'), f'{name}.nominal')
        c = number(item.get('coefficient'), f'{name}.coefficient')
        deviations = []
        for explicit,legacy in [('lower_deviation','minus'),('upper_deviation','plus')]:
            if explicit in item and legacy in item:
                raise ValueError(f'{name} gives both {explicit} and {legacy}')
            key = explicit if explicit in item else legacy
            deviations.append(number(item.get(key),f'{name}.{explicit}'))
        lower,upper = deviations
        if lower > upper:
            raise ValueError(f'{name} lower deviation exceeds upper deviation')
        law = item.get('distribution')
        if law not in ('uniform','triangular'):
            raise ValueError(f'{name} distribution must be uniform or triangular')
        if law == 'uniform' and 'mode_deviation' in item:
            raise ValueError(f'{name} uniform distribution has no mode')
        default_mode = Fraction(0) if lower <= 0 <= upper else (lower+upper)/2
        mode = (number(item['mode_deviation'],f'{name}.mode_deviation')
                if 'mode_deviation' in item else default_mode)
        if not lower <= mode <= upper:
            raise ValueError(f'{name} mode outside tolerance interval')
        parts.append(Part(name,nominal,nominal+lower,nominal+upper,c,law,nominal+mode))
    return Model(label(raw,'name'),label(raw,'unit'),number(raw.get('offset',0),'offset'),
                 acceptance,tuple(parts))


def unique_object(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key}')
        result[key] = value
    return result


def read_model(path):
    return parse_model(json.loads(Path(path).read_text(encoding='utf-8'),parse_float=Decimal,
                                  object_pairs_hook=unique_object))


def bound_values(model):
    low = {p.name:(p.lo if p.c >= 0 else p.hi) for p in model.parts}
    high = {p.name:(p.hi if p.c >= 0 else p.lo) for p in model.parts}
    def evaluate(witness):
        return model.offset + sum(p.c*witness[p.name] for p in model.parts)
    return (evaluate(low), low), (evaluate(high), high)


def analytic(model):
    low, high = bound_values(model)
    result = {'bounds': {}}
    for side,(value,witness) in zip(('low','high'), (low,high)):
        result['bounds'][side] = {'value':decimal_text(value),
                                  'witness':{k:decimal_text(v) for k,v in witness.items()}}
    mean = model.offset
    variance = Fraction(0)
    sensitivity = []
    for p in model.parts:
        center, spread = p.moments()
        mean += p.c*center
        contrib = p.c**2*spread
        variance += contrib
        sensitivity.append((contrib, p))
    rows = []
    for contribution,p in sorted(sensitivity,key=lambda pair:(-pair[0],pair[1].name)):
        rows.append({'name':p.name, 'signed_sensitivity':decimal_text(p.c),
                     'worst_case_span':decimal_text(abs(p.c)*(p.hi-p.lo)),
                     'variance_contribution':decimal_text(contribution),
                     'variance_share':float(contribution/variance) if variance else None})
    result.update(nominal=decimal_text(model.offset+sum(p.c*p.nominal for p in model.parts)),
                  analytic_mean=decimal_text(mean), analytic_variance=decimal_text(variance),
                  sensitivity=rows)
    return result


def wilson(hits,n):
    z = 1.959963984540054
    p = hits/n
    denom = 1+z*z/n
    center = (p+z*z/(2*n))/denom
    delta = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    return [0.0 if hits == 0 else center-delta, 1.0 if hits == n else center+delta]


def quantile(sorted_values, p):
    index = (len(sorted_values)-1)*p
    k = int(index)
    return sorted_values[k]+(index-k)*(sorted_values[min(k+1,len(sorted_values)-1)]-sorted_values[k])


def analyze(model, samples, seed):
    if not 2 <= samples <= 2_000_000:
        raise ValueError('samples must be between 2 and 2000000')
    calc = analytic(model)
    baseline = Fraction(calc['bounds']['low']['value'])
    span = Fraction(calc['bounds']['high']['value'])-baseline
    # Work in output space relative to its lower bound. Dimension offsets cancel exactly.
    rng = random.Random(seed)
    samplers = []
    for p in model.parts:
        width = abs(p.c)*(p.hi-p.lo)
        if not width:
            continue
        weight = float(width/span)
        if p.law == 'uniform':
            samplers.append((weight,None))
        else:
            mode_fraction = (p.mode-p.lo)/(p.hi-p.lo)
            mode = float(mode_fraction if p.c > 0 else 1-mode_fraction)
            samplers.append((weight,mode))
    cutoffs = [(v-baseline)/span for v in model.acceptance] if span else [v-baseline for v in model.acceptance]
    # Clamp far-away cutoffs before float conversion; normalized values live in [0,1].
    lo,hi = [float(min(2,max(-1,x))) for x in cutoffs]
    checkpoints = sorted({max(2,samples//4), max(2,samples//2), samples})
    mean = m2 = 0.0
    accepted = 0
    draws = []
    records = []
    width = float(span)
    base = float(baseline)
    if not all(map(math.isfinite,(base,width,width*width))):
        raise ValueError('output scale exceeds binary64 sampling range')
    for i in range(1,samples+1):
        value = math.fsum(w*(rng.random() if m is None else rng.triangular(0,1,m))
                          for w,m in samplers)
        draws.append(value)
        accepted += lo <= value <= hi
        delta = value-mean
        mean += delta/i
        m2 += delta*(value-mean)
        if i in checkpoints:
            records.append({'n':i,'mean':base+width*mean,'variance':width**2*m2/(i-1),
                            'mean_standard_error':width*math.sqrt(m2/((i-1)*i)),
                            'accepted':accepted,'yield':accepted/i,'yield_wilson95':wilson(accepted,i)})
    draws.sort()
    result = {'model':model.name,'unit':model.unit,'acceptance':[decimal_text(x) for x in model.acceptance],
              'assumption':'independent bounded components','seed':seed,'sample_count':samples,**calc}
    result['exact_yield'] = exact_probability(model,baseline,span)
    result['simulation'] = {**records[-1], 'checkpoints':records,
                            'quantiles':{str(p):base+width*quantile(draws,p)
                                         for p in (.01,.05,.5,.95,.99)}}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path,help='UTF-8 dimension chain JSON')
    parser.add_argument('--samples',type=int,default=20000)
    parser.add_argument('--seed',type=int,default=2026)
    parser.add_argument('--format',choices=['json','csv'],default='json',
                        help='full audit as JSON or variance contributions as CSV')
    args=parser.parse_args()
    try:
        result=analyze(read_model(args.model),args.samples,args.seed)
        if args.format=='csv':
            rows=result['sensitivity']
            writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        else:
            print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,OSError,OverflowError) as exc:
        parser.exit(2,f'stackscope: {exc}\n')


if __name__=='__main__':
    main()
