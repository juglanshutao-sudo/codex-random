# Independent release recheck · PEG Revision Witness

**PASS.** An independent character scanner reproduced every published weighted level and shortest rank. A separate grammar pair with Unicode input agreed with direct classification on all 9,331 selected words.

Reviewer `/root/release_systems` ran the archived project at `ccdc06c52006641f615717e6a0bdf3ae56200b94` on Linux with CPython 3.12.14, 2026-12-02 UTC. The SHA-256 of `cover.py` was `4f74b76470d4404e1515b253f66b62363f54538c02db90daa96ee926fb83251a`.

- `python3 -B -m unittest -v` passed all 25 tests, including the earlier Unicode replay and budget cases, the mislabeled saved example, and the large discarded lookahead tree. Directly relabeling a newly generated tree-change case as added made the public replay command exit 2.
- `python3 -B witness.py verify-cover examples/quoted.old.peg examples/quoted.new.peg evidence/quoted-cover.json` verified 1,093 representative words covering 69,810,262,081 concrete inputs.
- Wrote a separate quoted-field scanner that walks the word between its two delimiters and records text spans or two-code-point escape spans. The original mode reads backslash as text. Applied it in both modes to each word through length six over quote, backslash and one ordinary character. Weighted each word by 62 to the power of its ordinary-character count. Every per-length triple matched. Totals were 11,784 added, 250,110 removed and 738,360 changed trees. Computing ranks directly in the sorted 64-character alphabet yielded 417,858 added, 6,530 removed and 417,922 changed-tree for their shortest witnesses.

## Independent six-character grammar

The original and edited grammars were respectively

```peg
S <- (Special / Any)*
Special <- "ba"
Any <- .
```

```peg
S <- !"cc" (Special / Mark / Any)*
Special <- "ab"
Mark <- "b"
Any <- .
```

Ran `python3 -B witness.py cover old.peg new.peg --alphabet 'a🪶cλb7' --max-length 5 --json cover.json`, followed by `python3 -B witness.py verify-cover old.peg new.peg cover.json --expand`. In separate code, enumerated all 9,331 strings in length and code-point order. Inputs beginning with `cc` were removed. Among the rest, exactly the inputs containing `b` changed trees. This independent rule matched each length, all counts and both first ranks. There were 259 removed (first `cc`, rank 29) and 5,322 tree changes (first `b`, rank 4). The tool checked 1,365 representatives and its concrete expansion agreed. Incrementing the saved tree-witness rank by one caused verification to exit 1 with a witness mismatch.

These results apply to the declared operators, projection, alphabet and length. Larger domains and different parser implementations require their own comparisons. [Finite-cover argument and command reference](../README.md)
