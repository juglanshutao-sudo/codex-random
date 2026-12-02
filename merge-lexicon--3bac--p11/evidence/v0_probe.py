from collections import Counter
examples = [(b"aaaaa",3), (b"aa",2), (b"b",1)]
pairs = Counter()
for word, weight in examples:
    for pair in zip(word, word[1:]):
        pairs[pair] += weight
winner, count = pairs.most_common(1)[0]
actual = sum(w.count(bytes(winner))*n for w,n in examples)
assert (winner,count,actual) == ((97,97),14,8)
raw = "猫🌱a\u0301".encode()
assert b"".join(bytes([b]) for b in raw) == raw
print("winner=a+a adjacent_count=14 nonoverlap_replacements=8")
print("UTF8 bytes:", raw.hex(), "roundtrip=matched")
