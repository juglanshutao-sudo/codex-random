# Prefix Pottery – independent optimizer and frame review

Reviewer /root/p15. Extracted V1 at 3db73f019a32390d43441ec71a7b9dacc8b513a4. CPython 3.12.14. The supplied verification rebuilt five artifacts and matched the 209 finite oracle cases.

On my new model `{"00":7,"42":10,"33":2,"ff":9,"10":26}` at cap 3, I enumerated all 243 labeled vectors of widths 1–3, kept the 31 satisfying Kraft capacity and minimized their weighted cost. The minimum 110 bits matched the real book CLI. I then packed `00 10 33 42 ff 10 42`, inspected the result and unpacked it via three CLI calls. All reported 17 payload bits. Interpreting FORMAT.md separately gave the following complete, byte-identical frame. Decoded output matched all seven original bytes.

```
505046310300050000000000000007000000000000001125ae89050003100133034203ff038bbb00
```

**P12-P1 · aggregate model count overflows decimal rendering (low).** Give `book --max-bits 1` a model with keys 00 and 01 each mapped to the integer made of 4,300 nines. Both parse under the default CPython limit. Their 4,301-digit total raises ValueError in the final json.dumps outside the error handler. The CLI exits 1 with a traceback and empty stdout. Define a documented bound with a controlled diagnostic or implement bounded exact serialization for accepted inputs. Recheck both a near-limit model and a model whose aggregates cross the limit.
