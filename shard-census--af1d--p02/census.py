"""Bounded bottom-k+1 shard sketches and two deterministic transfer protocols."""
import hashlib
import heapq
from dataclasses import dataclass

SPACE = 1 << 64


def rank(value, seed):
    """Return a stable 64-bit rank. Distinguish integer IDs from string IDs."""
    if type(value) is int:
        encoded = b'i' + str(value).encode('ascii')
    elif type(value) is str:
        encoded = b's' + value.encode('utf-8')
    else:
        raise ValueError('IDs must be integers or strings')
    digest = hashlib.blake2b(encoded, key=seed.to_bytes(8, 'big'), digest_size=8)
    return int.from_bytes(digest.digest(), 'big')


def validate(k, page, seed):
    if k < 2 or page < 1 or not 0 <= seed < SPACE:
        raise ValueError('k must be >= 2, page >= 1, and seed an unsigned 64-bit integer')


def local_sketch(rows, k, seed):
    """Retain only the smallest k+1 distinct ranks using a bounded max-heap."""
    retained, largest = set(), []
    for item in rows:
        h = rank(item, seed)
        if h in retained:
            continue
        if len(largest) < k + 1:
            heapq.heappush(largest, -h)
        elif h < -largest[0]:
            retained.remove(-heapq.heapreplace(largest, -h))
        else:
            continue
        retained.add(h)
    return sorted(retained)


@dataclass
class Meter:
    requests: int = 0
    words: int = 0
    trace: list | None = None

    def receive(self, shard, start, count):
        self.requests += 1
        self.words += count
        if self.trace is not None:
            self.trace.append(dict(shard=shard, offset=start, count=count))


def eager(sketches, k):
    meter = Meter()
    merged = set()
    for shard, items in enumerate(sketches):
        meter.receive(shard, 0, len(items))
        merged.update(items)
    return tuple(sorted(merged)[:k + 1]), meter


def paged(sketches, k, page, trace=False):
    """Model a server returning one requested slice and an end-of-stream flag."""
    meter = Meter(trace=[] if trace else None)

    def receive(shard):
        start = 0
        source = sketches[shard]
        while True:
            chunk = source[start:start + page]
            meter.receive(shard, start, len(chunk))
            yield from chunk
            start += len(chunk)
            if start == len(source):  # EOF metadata accompanies every response
                return

    merged = []
    for h in heapq.merge(*(receive(i) for i in range(len(sketches)))):
        if not merged or h != merged[-1]:
            merged.append(h)
            if len(merged) == k + 1:
                break
    return tuple(merged), meter


def estimate(signature, k):
    if len(signature) <= k:
        return len(signature)
    return k * SPACE / (signature[-1] + 1)


def evaluate(shards, k, seed):
    # The oracle sees original IDs, never local sketches.
    union = set().union(*shards)
    reference = tuple(sorted({rank(item, seed) for item in union})[:k + 1])
    sketches = [local_sketch(shard, k, seed) for shard in shards]
    baseline, meter = eager(sketches, k)
    if baseline != reference:
        raise AssertionError('eager signature differs from raw-ID oracle')
    return sketches, reference, meter, len(union)


def compare(prepared, k, page, trace=False):
    sketches, reference, baseline, truth = prepared
    signature, sampled = paged(sketches, k, page, trace)
    if signature != reference:
        raise AssertionError('paged signature differs from raw-ID oracle')
    predicted = estimate(signature, k)
    extra = sampled.requests - baseline.requests
    saved = 8 * (baseline.words - sampled.words)
    result = dict(truth=truth, estimate=predicted, exact_mode=len(signature) <= k,
                  relative_error=(predicted - truth) / truth if truth else 0.0,
                  eager_bytes=baseline.words * 8, paged_bytes=sampled.words * 8,
                  eager_requests=baseline.requests, paged_requests=sampled.requests,
                  saved_fraction=saved / (8 * baseline.words) if baseline.words else 0.0,
                  breakeven_bytes_per_extra_request=saved / extra if extra else None,
                  oracle_match=True)
    if trace:
        result['signature_hex'] = [f'{h:016x}' for h in signature]
        result['page_trace'] = sampled.trace
    return result
