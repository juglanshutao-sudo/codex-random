"""Cold exact analysis of 100 public strips at the specified ceiling."""
from pathlib import Path
import platform
import statistics
import sys
from time import perf_counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from parliament import Game, MAX_WIDTH, deal, future

elapsed=[]
states=[]
for seed in range(100):
    game=Game(deal(seed,MAX_WIDTH))
    future.cache_clear()
    start=perf_counter()
    game.options()
    elapsed.append(1000*(perf_counter()-start))
    states.append(future.cache_info().misses)
print(f"Python {platform.python_version()} / {platform.system()} {platform.machine()}")
print(f"width {MAX_WIDTH}; seeds 0..99; cold cache each strip")
print(f"median {statistics.median(elapsed):.3f} ms; maximum {max(elapsed):.3f} ms")
print(f"memoized calls per strip {min(states)}..{max(states)}")
