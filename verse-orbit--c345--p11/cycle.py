"""The edition's rule: each three-character phrase also admits its inversion."""
from collections import defaultdict
from hashlib import sha256
import re

HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
MAX_TRIALS = 150_000

def validate(vocab):
    if not isinstance(vocab, dict) or set(vocab) != {"title", "phrases"}:
        raise ValueError("词表需含 title 和 phrases 两项。")
    title, phrases = vocab["title"], vocab["phrases"]
    if not isinstance(title, str) or not (1 <= len(title) <= 6) or not all(map(HAN.fullmatch, title)):
        raise ValueError("title 须为一至六个汉字。")
    if not isinstance(phrases, list) or not (1 <= len(phrases) <= 128):
        raise ValueError("phrases 须含一至一百二十八条三字句。")
    pairs = set()
    for phrase in phrases:
        if not isinstance(phrase, str) or len(phrase) != 3 or not all(map(HAN.fullmatch, phrase)):
            raise ValueError(f"需要三个汉字组成的句子：{phrase!r}")
        if len(set(phrase)) != 3:
            raise ValueError(f"主、谓、宾须各异：{phrase}")
        pair = min(phrase, phrase[::-1])
        if pair in pairs:
            raise ValueError(f"正反方向已经收录过此句：{phrase}")
        pairs.add(pair)
    return sorted(pairs)

def solve(vocab, seed, length, anchor, required):
    phrases = validate(vocab)
    if not 0 <= seed <= 999999:
        raise ValueError("种子范围为 0 到 999999。")
    if not 3 <= length <= 8:
        raise ValueError("环长范围为三至八句。")
    if not HAN.fullmatch(anchor) or not all(map(HAN.fullmatch, required)):
        raise ValueError("锚点须为一个汉字；必含约束请连续填写汉字。")
    choices = defaultdict(list)
    for phrase in phrases:
        for directed in [phrase, phrase[::-1]]:
            choices[directed[0]].append(directed)
    if anchor not in choices:
        raise ValueError(f"锚点“{anchor}”未出现在任何句端。")
    missing = set(required) - set("".join(phrases))
    if missing:
        raise ValueError("词表缺少必含字：" + "".join(sorted(missing)))
    for options in choices.values():
        options.sort(key=lambda s: sha256(f"{seed}/{s}".encode()).digest())
    trials = 0

    def walk(path, vertices, verbs):
        nonlocal trials
        current = path[-1][-1] if path else anchor
        for phrase in choices[current]:
            trials += 1
            if trials > MAX_TRIALS:
                raise ValueError("搜索达到上限，仍未确定是否有解。请缩短环长或缩小词表。")
            verb, target = phrase[1:]
            if verb in verbs:
                continue
            last = len(path) + 1 == length
            if last:
                if target == anchor and set(required) <= vertices | verbs | {verb}:
                    return path + [phrase]
            elif target not in vertices:
                found = walk(path + [phrase], vertices | {target}, verbs | {verb})
                if found:
                    return found
        return None

    forward = walk([], {anchor}, set())
    if forward is None:
        raise ValueError(f"无闭环：从“{anchor}”出发，{length} 句，物与动词各不重复，必含“{required}”。")
    return {
        "format": "verse-orbit/1",
        "title": vocab["title"],
        "seed": seed, "length": length, "anchor": anchor, "required": required,
        "ring": "".join(p[:2] for p in forward),
        "forward": forward,
        "return": [p[::-1] for p in reversed(forward)],
        "vocabulary": vocab,
    }
