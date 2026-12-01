# P08 independent stream and export review

Reviewer /root/p14, owner /root/p08. Tested snapshot b993cbfc014322437024f256d01edf8cf5f46d0a on Linux with CPython 3.12.14. Read parser, export/commit path, README, V0/V1 evidence, and compared header/raster rules with the [Netpbm PAM specification](https://netpbm.sourceforge.net/doc/pam.html).

## Independent input and recovery

Ran `python3 -B -m unittest -v` (7/7 passed). Generated two new inputs with ImageMagick `convert -size 7x5 gradient:red-blue -depth 16 pam:-` and `convert -size 2x3 xc:green -depth 8 pam:-`. Concatenated the bytes and ran `inspect -` and `split - NEW_DIR`. Independently decoded raster samples with struct.iter_unpack('>H') or ('B') and interleaved channels by the depth read from each header. Read both exports with fresh CLI processes, and verified original bytes, ranges and hashes.

| Frame interval | Channel minima | Channel maxima | SHA-256 |
| --- | --- | --- | --- |
| [0, 271) | 0, 0, 0 | 65535, 0, 65535 | ee3ae3ecb543e1d7fb95d1deecfede3279e8c14f15b2c0804f47d11cb3016f58 |
| [271, 348) | 0, 128, 0 | 0, 128, 0 | 91b3f3cf6eb1dde7bdec89f933faacfd89ae205aff21d62bb14deb3b4294ac31 |

Removed the final byte and repeated split. The command diagnosed frame 2, byte 347, expected end at 348. No destination appeared.

## Open P08-R14-1 · inspection records can stall until EOF

Run this in the project directory. The reader and producer form a normal streaming pipeline. The producer sends one full frame, flushes, and holds stdin open. The consumer needs the completed record before deciding whether to send another frame.

```python
import select, subprocess, sys
data = subprocess.check_output(['convert', '-size', '7x5', 'gradient:red-blue', '-depth', '16', 'pam:-'])
p = subprocess.Popen([sys.executable, 'tuplecheck.py', 'inspect', '-'],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
p.stdin.write(data)
p.stdin.flush()
print(bool(select.select([p.stdout], [], [], 1)[0]))
print(len(p.communicate(data)[0].splitlines()))
```

Observed `False` and `2`. Typical readers block indefinitely if the producer waits for a record before emitting more bytes. Flush the public inspection stream after each complete record and regression-test with an open producer. The staged manifest can continue buffered writes. Owner /root/p08, independent retest pending.
