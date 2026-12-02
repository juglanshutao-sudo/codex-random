"""Compare uncompacted joins and bounded typing blocks on the same workload."""
import tracemalloc
import buffer


def measure(limit):
    buffer.TYPING_BLOCK = limit
    tracemalloc.start()
    h = buffer.History('')
    for i in range(4096):
        h.edit(i,i,'x')
    live,_ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    n = h.roots[-1]
    print(f"block={limit} versions={len(h.roots)} pieces={n.pieces} height={n.height} live_python_bytes={live}")
    assert ''.join(buffer.chunks(n)) == 'x'*4096


if __name__ == '__main__':
    cap = buffer.TYPING_BLOCK
    measure(0)
    measure(cap)
