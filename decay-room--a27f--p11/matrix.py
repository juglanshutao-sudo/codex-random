"""Print all known-answer trials as CSV; the case names describe the injected conditions."""
import csv
import itertools
import sys
from decay import analyze
from examples import response


def cases():
    for rate, target, gain, seed in itertools.product((8000, 16000), (.35,.60,.85),
                                                     (.15,.7), (11,37)):
        yield 'clean', rate, target, gain, seed, response(
            rt60=target, duration=2*target, rate=rate, gain=gain, seed=seed)
    for rate, gain, seed in itertools.product((8000, 16000), (.15,.7), (11,37)):
        for kind in ('short', 'noise', 'fade'):
            duration = .12 if kind == 'short' else 1.2
            noise = 0. if kind == 'short' else .016
            s = list(response(rate=rate, duration=duration, gain=gain, seed=seed, noise=noise))
            if kind == 'fade':
                s = [x * 10**(-2*min(1., max(0., (i/rate-1.02)/.06))) for i,x in enumerate(s)]
            yield kind, rate, .6, gain, seed, s


def main():
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['case', 'rate_hz', 'reference_s','gain','seed','window',
                     'status','estimate_s','relative_error_pct','reasons'])
    for name, rate, rt, gain, seed, samples in cases():
        report, _ = analyze(list(samples),rate)
        for key, fit in report['fits'].items():
            estimate = fit['seconds']
            writer.writerow([name,rate,rt,gain,seed,key,fit['status'],
                             f'{estimate:.9f}' if estimate else '',
                             f'{100*(estimate/rt-1):.7f}' if estimate else '',
                             '|'.join(fit['reasons'])])


if __name__ == '__main__':
    main()
