"""Write all 3,072 seeded paths' summary rows to stdout."""
import csv
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root/'tests')]
from board import Board
from oracle import read


def main():
    table = csv.writer(sys.stdout, lineterminator='\n')
    table.writerow(['a','b','side','seed','steps','carries','rim_bits_msb_first','value'])
    for a in range(32):
        for b in range(32):
            for seed in (17, 29, 41):
                game = Board(a,b,6)
                game.finish(seed=seed)
                _,counts = read(game.record())
                digits = ''.join(map(str,reversed(counts))).lstrip('0') or '0'
                table.writerow([a,b,6,seed,len(game.steps),len(game.parents),digits,int(digits,2)])


if __name__ == '__main__':
    main()
