"""Enumerate every signed rotation in a four-seat paper-model facsimile."""
import csv
import itertools
import json
import sys
from pathlib import Path

# Fixed platter labels, clockwise from the top. Each starts with three portions.
DISHES = "藕鱼笋芋"
LIGHTS = ((0, 2), (1, 3), (0, 1), (2, 3), (0, 3), (1, 2))
WISHES = "鱼笋藕芋"


def play(moves):
    portions = [3] * 4
    bowls = [[] for _ in range(4)]
    heading = 0
    for turn, step in enumerate(moves):
        heading = (heading + step) % 4
        for seat in LIGHTS[turn]:
            well = (seat - heading) % 4
            if portions[well]:
                bowls[seat].append(DISHES[well])
                portions[well] -= 1
    fed = [len(bowl) >= 2 and wish in bowl for bowl, wish in zip(bowls, WISHES)]
    return bowls, sum(fed)


def main(directory):
    directory.mkdir(exist_ok=True, parents=True)
    winners = []
    starting = {}
    with (directory / 'four-seats.csv').open('w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['moves', '北碗', '东碗', '南碗', '西碗', '达标席'])
        for moves in itertools.product((-1, 0, 1), repeat=6):
            bowls, fed = play(moves)
            writer.writerow([' '.join(map(str, moves)), *(''.join(b) for b in bowls), fed])
            if fed == 4:
                winners.append(moves)
                starting[str(moves[0])] = starting.get(str(moves[0]), 0) + 1
    # Pick a winning sequence that begins with an unfulfilled first wish.
    rebound = next(m for m in winners if sum(WISHES[i] in b for i,b in enumerate(play(m[:1])[0])) == 0)
    summary = {'enumerated': 3**6, 'wins': len(winners), 'wins_by_first_move': starting,
               'two_witnesses': winners[:2], 'recovery': rebound,
               'recovery_first_bowls': play(rebound[:1])[0], 'recovery_final_bowls': play(rebound)[0],
               'setup': {'platter': DISHES, 'portions': [3]*4, 'wishes': WISHES, 'lights_zero_based': LIGHTS}}
    (directory / 'four-seats.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    print(summary)


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
