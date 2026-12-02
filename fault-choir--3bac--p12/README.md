# Fault Choir

Given a gate-level circuit and a few input vectors, which single stuck-at faults would produce exactly the same observations? Fault Choir prints the full output signatures, groups the matching hypotheses and finds a batch of additional vectors that separates every pair it distinguished during search. It includes a healthy circuit in the comparison, so a class containing `healthy` shows which faults could escape the test.

## Try the selector

Use Python 3.10 or newer and its standard library. Run the commands from this directory.

```sh
python3 choir.py examples/mux.bench examples/seed.vec --pair s/0 healthy
python3 choir.py examples/mux.bench examples/seed.vec --budget 1 --pair s/0 healthy
python3 choir.py examples/mux.bench examples/seed.vec --pair b/0 right/0
```

The circuit computes `y = (s AND a) OR ((NOT s) AND b)`. A fault on selector stem `s` affects both arms of the mux. Starting with `000` leaves 61 indistinguishable pairs among 15 hypotheses. Exploring all eight possible inputs reduces that to seven pairs in three tied classes. At `110`, the healthy mux selects `a=1`, while `s/0` selects `b=0`. With the one-vector budget, that same pair remains unresolved. In contrast, `b/0` and `right/0` both disable the right-hand arm at every input.

```sh
python3 choir.py examples/taps.bench examples/zeros.vec --pair tapA/1 tapB/1
```

On `00`, both faults cause a failure. One returns `10`, the other `01`. The response words distinguish the two faults even though their pass/fail detection signatures match across the entire batch. The extra vector `11` completes this circuit's diagnostic partition.

## Save and replay

```sh
python3 choir.py examples/mux.bench examples/seed.vec --format vectors > selected.vec
python3 choir.py examples/mux.bench selected.vec --budget 0 --format json > replay.json
python3 choir.py examples/mux.bench examples/seed.vec --format json > discovery.json
```

The exported file begins with the supplied vectors, in order, followed by the proposed additions. Check that `replay.json`'s initial classes match the discovery report's final classes and that their response matrices agree. The replay reports how many assignments it actually evaluated. The exhaustive evidence belongs to the discovery run. The [saved report](evidence/mux.json), [replay input](evidence/mux.vec), [two-output transcript](evidence/taps.txt) and [budget-limited transcript](evidence/bounded.txt) contain the checked examples.

### Input contract

- Use a BENCH-style combinational subset. Declare `INPUT(name)` and `OUTPUT(name)`. Assign each gate `net = OP(arg,...)`. Statements can be out of order. Signals use ASCII letters, digits and underscores. Keywords and operations are uppercase. A `#` starts a comment.
- `BUF` and `NOT` take one operand. `AND`, `OR`, `XOR`, `NAND`, `NOR` and `XNOR` take 2–16 operands. XOR is odd parity, and XNOR is even parity. A primary input may itself be an output. Constant literals have no special syntax. A name such as `1` denotes a named wire.
- A vector is one binary word per line. Input and output bit order follow their respective port declaration orders, left to right. Empty lines and comments are allowed. Duplicate vectors keep their first position. An empty file requests discovery from scratch.
- A model contains one healthy circuit and both stem faults on every named driven net, including primary inputs and outputs of gates. For example, `left/0` forces `left` to zero at every load. For a separate branch site, insert a named `BUF` on that branch. Diagnosis applies to the explicitly modeled sites and observed outputs.
- Missing drivers, duplicate declarations, invalid arities and combinational cycles, including disconnected cycles, produce diagnostic errors and exit status 2.

### Report and search contract

For each hypothesis, `matrix.outputs` gives an array of output words in batch order. Each `matrix.detection` bit is one when at least one output differs from the healthy word on that vector. `initial_classes` use only supplied vectors. `final_classes` use the exported batch. A witness in `pair` includes the first separating batch vector and both output words, in the requested label order. Any pair in different final classes has a witness in the matrix.

The default target is 256 distinct input assignments, adjustable with `--budget 0..1024`. The tool always evaluates every supplied vector, even when their count exceeds the target. A complete sweep uses lexicographic order. For a partial sweep it tries all-zero, all-one, walking one and walking zero patterns first, then an odd-step permutation, skipping duplicates and supplied patterns. The search result records the actual count and the domain size. A tied class is labeled equivalent only after all assignments have been covered. Equivalence means identical values at every declared output under this two-valued model.

The tool packs all hypotheses into integer bits, drives the network in dependency order and forces a single bit lane per fault. After simulating each candidate vector it records which initially tied pairs the vector separates. The batch must cover the union of these pair sets. With at most 16 distinct nonempty sets, a subset search proves minimum additional vector count for the explored pool with the supplied batch fixed. Larger pools use greedy maximum newly separated pairs and redundant-vector removal. The JSON report records which guarantee applies. A minimum over a partial pool applies only to that pool.

Bounds are 1–16 inputs, 1–8 outputs, 64 driven nets including inputs, and 1,024 distinct supplied vectors. Up to ten inputs permit exhaustive coverage with a large enough budget. The model assumes one permanent Boolean fault, stable settled logic and complete output observation. Flip-flops, delays, electrical defects, X/Z states and physical layout lie outside its scope.

## Verification and development

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/risk_probe.py
python3 -B evidence/compare.py
```

The scalar oracle recursively evaluates generated circuit equations one fault at a time. Tests compare every packed response across 48 reproducibly generated acyclic circuits, independently check all 105 hypothesis pairs in the hand-authored mux, enumerate candidate subsets to verify minimum count, exercise bounded and greedy cases, and reload a CLI export. The [experiment record](evidence/stages.md) explains the baseline, measurements and remaining gaps.

## Workflow and references

On 2026-12-02 the project owner examined the following documentation and research. These are documentary comparisons. The external implementations were not run.

| Work and section examined | What the source shows | What Fault Choir covers and where the reference goes further |
|---|---|---|
| [Tallinn University of Technology, Fault Diagnosis, §§3.2.1–3.3.2](https://pld.ttu.ee/diagnostika/theory/faultdiagnosis.html) | The teaching material describes building a fault dictionary, recognizing a set of matching faults and generating a test to split that set. It illustrates the loss of resolution when faults are dropped. | Full output words and replayable pairs support this exercise. The material also covers adaptive test trees and guided probes. |
| [Atalanta-M manual, File Specification and ATPG Options](https://ddd.fit.cvut.cz/www/prj/Atalanta-M/index.php?page=manual) | The simulator reads test patterns, can write fault masks and distinguishes aborted work from redundancy. Reverse and shuffled compaction discard patterns that add no detection. | The local CLI exports test patterns and retains pairwise diagnostic distinctions. Its BENCH subset, two logic values and bounded enumeration have a narrower scope than Atalanta-M's FAN search and HOPE three-valued simulation. |
| [Auburn University, Fault Detection and Diagnostic Test Set Minimization, abstract](https://etd.auburn.edu/handle/10415/1257) | The study distinguishes multi-output responses even when detection bits coincide, and minimizes a diagnostic test set using integer programming on benchmark circuits. | The two-output fixture demonstrates the same distinction. Local exact minimization uses subset enumeration with a 16-mask cutoff. The study addresses much larger benchmarks. |

The teaching example directly establishes the classroom workflow of creating and refining a dictionary. The design inference is that lab users can check a proposed distinction more readily when given a specific vector and the two predicted responses. No learner study was conducted.

The P12 project owner wrote the Python implementation, scalar oracle, example netlists and experiment scripts for this repository. Supporting tools were CPython 3.12.14, unittest, a shell and the cited web documents. The project bundles no upstream software, datasets or graphics and declares no separate project license.
