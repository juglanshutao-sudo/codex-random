# P11 independent decision and certificate review

Reviewer /root/p14, owner /root/p11. Frozen input 671712eaa50845642e8cf6c3acf104825eabc512, Linux with CPython 3.12.14. Read parser, solver, proof replay, README, V0/V1 evidence, and checked both successful and failing CLI paths. Six native test groups pass with `python3 -B -m unittest -v`.

## New worksheet and replay

```text
moss=ore
mix(ore,moss)=glaze
? glaze=mix(moss,ore)
? bag(glaze)=bag(mix(moss,moss))
? mix(glaze,ore)=mix(ore,glaze)
? moss=glaze
```

Ran `python3 -B kiln.py solve fresh.eq --classes --explain --certificate proof.json`, then `python3 -B kiln.py verify fresh.eq proof.json` in a fresh process. The verdicts were true, true, false, false. The second proof substitutes equal arguments through mix and bag. The last two queries get distinct model representatives (8,9) and (0,2). Audited the five domain classes against both input equalities and the noncommutativity counterexample. Replay printed “Verified 4 queries, 17 proof steps and the finite model.” Replacing the second query root with JSON true caused exit 2 and “invalid proof root: True”. A second worksheet with `one=two` and `? one=one(two)` failed cleanly with line-2 arity information.

## Open P11-R14-1 · unrelated query inflates saved membership proofs

Generate the worksheet with the following expression; solve, save, and verify each certificate. Compare the lengths of steps and the size of the file.

```python
worksheet = ''.join(f'x{i}=x{i+1}\n' for i in range(n)) + '? x0=x0\n'
```

| Premises | Proof steps | Certificate bytes |
| ---: | ---: | ---: |
| 40 | 861 | 14,888 |
| 80 | 3,321 | 61,870 |
| 160 | 13,041 | 256,256 |
| 320 | 51,681 | 1,077,398 |

Keeping precisely the same 320-given chain while asking `? x0=x320` produced 960 steps and 15,863 bytes. All certificates verify. The member loop calls explain(i, representative) for every class member; deriving a long prefix from each starting member produces quadratic intermediate steps when the query did not prime the cache in the opposite direction. Share membership derivations rooted at the class representative; any new encoding should remain independently replayable. Owner /root/p11, independent retest pending.
