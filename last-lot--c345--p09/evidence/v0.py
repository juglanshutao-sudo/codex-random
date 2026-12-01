"""Two-remaining-lot executable design spike; credits and scores are integer."""
from itertools import product
import json
# Competitor clears the first object at 5 or the second at 6. Starting cash is 8.
def choices(existing):
    results = []
    for buy_first, buy_second in product([False, True], repeat=2):
        balance = 8 - buy_first * 5 - buy_second * 6
        if balance < 0: continue
        glazes = existing + (['blue'] if buy_first else []) + (['red'] if buy_second else [])
        score = 3 * (buy_first + buy_second) + 5 * len(set(glazes)) + balance // 2
        results.append(dict(first=buy_first, second=buy_second, balance=balance, score=score))
    return sorted(results, key=lambda row: -row['score'])
if __name__ == '__main__':
    data = {s: choices([s]) for s in ['red', 'blue']}
    assert data['red'][0]['first'] and data['blue'][0]['second']
    print(json.dumps(data, indent=2))
