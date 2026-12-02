"""Reference parser using whole-codeword matches, independent of the trie scanner."""


def literal_decode(words, bits):
    boundaries = [0]
    decoded = []
    start = 0
    while start < len(bits):
        for symbol, word in words.items():
            if bits.startswith(word, start):
                start += len(word)
                boundaries.append(start)
                decoded.append(symbol)
                break
        else:
            break  # An incomplete last word is a possible result of deletion.
    return decoded, boundaries


def oracle_delay(words, message, drop, horizon):
    clean = "".join(words[symbol] for symbol in message)
    noisy = clean[:drop] + clean[drop + 1:]
    _, original_ends = literal_decode(words, clean)
    _, damaged_ends = literal_decode(words, noisy)
    for delay in range(min(horizon, len(noisy) - drop) + 1):
        if drop + delay in damaged_ends and drop + delay + 1 in original_ends:
            return delay
    return None


if __name__ == "__main__":
    example = dict(A="1", B="011", C="010", D="001", E="000")
    message = "BCDAEB"
    lags = [oracle_delay(example, message, d, 16) for d in (0, 1, 3)]
    print("Fig. 7.1, deleted bit positions 1, 2, 4: lags in surviving bits", lags)
    assert lags == [2, 7, 5]
    print("True recovery coordinates (consumed original bits)", [d + lag + 1 for d, lag in zip((0, 1, 3), lags)])
