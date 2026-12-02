"""Time the core (no file I/O). Exact reconstruction required for each measured pair."""
from platform import python_version, machine
from statistics import median
from time import perf_counter
from pyramid import analyze, synthesize

if __name__ == '__main__':
    print(f'Python {python_version()} / {machine()}; median of three; full depth')
    for h,w in [(125,127),(255,257),(511,513)]:
        samples = [[(x*13+y*29+x*y)%1021 - 510 for x in range(w)] for y in range(h)]
        times=[]
        for _ in range(3):
            begin=perf_counter()
            rebuilt=synthesize(analyze(samples))
            times.append(perf_counter()-begin)
            if rebuilt != samples:
                raise ValueError('round trip failed')
        print(f'{w}x{h}  {median(times):.4f} seconds  {round(h*w/median(times))} pixels/second')
