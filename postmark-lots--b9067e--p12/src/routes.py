"""Pure paper model for the Yàn Bèi Lǐ lot book. Only the standard library."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MS = json.loads((ROOT / 'text/letters.json').read_text(encoding='utf-8'))
VOICES = tuple(MS['voices'])
QUESTIONS = ('甲', '乙', '丙')
GATES = (4, 12, 17)
STAMPS = (
    ('指旋', '窗帘', '散墨'), ('门槛', '水缸', '纸带'),
    ('围裙', '线结', '克数'), ('旧姓', '后座', '台阶'),
    ('门楣', '慢钟', '双日'), ('拇指', '棉衣', '空格'),
)
# Each column is a different walk through the district. Each of a street's
# three visits must enter through another door.
WALKS = ((0, 3, 1, 5, 2, 4), (4, 2, 5, 1, 3, 0), (1, 5, 3, 0, 4, 2))
# A deliberately interleaved physical collation, independent of street order.
LEAVES = ((3, 2), (0, 0), (5, 1), (1, 2), (4, 0), (2, 1),
          (0, 2), (3, 0), (1, 1), (5, 2), (2, 0), (4, 1),
          (1, 0), (5, 0), (3, 1), (0, 1), (4, 2), (2, 2))
PAGE = {leaf: i + 5 for i, leaf in enumerate(LEAVES)}

def next_leaf(leaf):
    obj, voice = leaf
    # Rotate in the opposite direction on alternate streets.
    return obj, (voice + (1 if obj % 2 == 0 else -1)) % 3

def entry(question, die):
    if question not in QUESTIONS or not 1 <= die <= 6:
        raise ValueError('问号须为甲、乙、丙，骰值须为 1 至 6。')
    q = QUESTIONS.index(question)
    obj = WALKS[q][die - 1]
    return obj, (q + obj) % 3

def trace(question, die):
    first = entry(question, die)
    second = next_leaf(first)
    third = next_leaf(second)
    obj, voice = first
    piece = MS['pieces'][obj]
    return dict(question=question, die=die, street=piece['street'],
                gate=GATES[voice], object=piece['mark'], stamp=STAMPS[obj][voice],
                voices=[MS['voices'][VOICES[t[1]]] for t in (first, second, third)],
                pages=[2, 3, 4, PAGE[first], 23, PAGE[second], 24],
                third=PAGE[third])

def all_routes():
    return [trace(q, d) for q in QUESTIONS for d in range(1, 7)]

def validate(rows, leaves=LEAVES):
    assert len(rows) == 18 and len(set(r['pages'][3] for r in rows)) == 18, '首封重复'
    assert len(set(r['stamp'] for r in rows)) == 18, '回邮戳重复'
    assert len(set(r['pages'][5] for r in rows)) == 18, '回信重复'
    for r in rows:
        first, second, third = (leaves[p-5] for p in (r['pages'][3], r['pages'][5], r['third']))
        assert len({first[0], second[0], third[0]}) == 1, '异物错投'
        assert len({first[1], second[1], third[1]}) == 3, '同声重投'
        assert r['pages'][:3] == [2, 3, 4] and r['pages'][4] == 23 and r['pages'][-1] == 24, '缺少出口'

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='复演签书的纸上读径。')
    parser.add_argument('question', choices=QUESTIONS)
    parser.add_argument('die', type=int, choices=range(1, 7))
    a = parser.parse_args()
    print(json.dumps(trace(a.question, a.die), ensure_ascii=False, indent=2))
