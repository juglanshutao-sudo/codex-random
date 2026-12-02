# Marginalia

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

A solo terminal mystery set at a bookbinder’s bench. A commission has come apart. Interview a press tender, a stitcher and a reader. File a binding that the ledger can actually prove.

Start in this directory with Python 3.10 or newer. The game uses the standard library and runs offline.

```sh
python3 marginalia.py
python3 marginalia.py play --mode binder --seed nightglass --save nightglass.json
```

The apprentice receives four folios and five interviews. A binder receives five folios and seven interviews. Every fresh case has a guaranteed route within its budget. Your choice of questions determines whether you keep that guarantee. Invalid or already-settled testimony costs nothing. An interview is one yes/no answer, and the clerk's hints are free.

| Command | What the witness knows |
| --- | --- |
| `ink AB` | Whether A precedes B anywhere in the book |
| `seam AB` | Whether A and B touch, in either order |
| `fold ABC` | Whether B lies somewhere between A and C, in either order |
| `ledger` | Reread testimony and count the orders it permits |
| `hint` | Request a next question whose two outcomes still allow proof within budget, when possible |
| `bind ADBC` | Make an irreversible final reading. Include every available letter once |
| `save my case.json` | Save now and after subsequent moves |
| `quit` | Leave the desk |

A correct, uniquely supported reading earns **certified**. A correct guess with competing readings earns **unproven**. A wrong submission earns **misbound**. At the end, the clerk gives the smallest set of interviews that implies the full ledger. For a unique reading, remove any one entry from this proof to see a specific competing order. For an uncertified binding, compare the answers two readings would give to a filed or hypothetical interview. Post-game questions never consume interviews. Seeds select one of three commissioned books and a concealed order. A shared seed and mode identify the same case.

### Try a recorded commission

```sh
python3 marginalia.py play --seed plum --save my-plum.json < examples/plum.moves
python3 marginalia.py replay my-plum.json
python3 marginalia.py replay examples/plum.json --json
python3 marginalia.py replay examples/ambiguous.json
python3 history/verify_exhibits.py
python3 -m unittest -v
python3 history/v0.py
```

To continue an unfinished case, run `python3 marginalia.py resume "my case.json"`. If an autosave fails during play, your latest moves stay at the desk. Enter `save another path.json` to rescue the case, even after a final binding. Use a fresh filename for a new case. Saves replace their named destination. Replay checks every answer and every legal move against the generated case. The file is an editable record with deterministic validation. A changed seed and a fully consistent new history constitute a different valid case.

### How the desk works

A question partitions at most 120 possible orders into two sets. The oracle searches for a question for which both subsets fit the remaining decision-tree depth. A pigeonhole bound rejects oversized branches. Once sealed, the certificate enumerates subsets of the recorded testimony in ascending size and returns the first one with exactly the same surviving orders. The independent predicate checks in the tests use projected subsequences and substring matches.

Three commissioned books share witness rules and differ in folio descriptions, commission and ending. Play is keyboard-only plain text with no timing, animation, ANSI escape codes or required terminal width. The seed space reuses the finite order and story combinations. The reconstruction concerns folio order; the commission prose supplies its context.

See [reference comparisons](references.md), [iteration evidence](history/versions.md), [sample play](evidence/plum-play.txt) and the [machine-readable proof](evidence/plum-proof.json). All dialogue, case text and source in this directory were authored for Marginalia. The sources below are design references.

[Independent V1 review](reviews/p02-v1.md) · [V2 repair checks](evidence/v2-save-recovery.txt) · [V3 ending checks](evidence/v3-exhibits.json) · [Unasked interview example](evidence/ambiguous-play.txt)
