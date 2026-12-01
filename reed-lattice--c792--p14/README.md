# Reed Lattice

Recover missing spaces using counts from your own word-spaced corpus. Inspect the competing readings, see which words the model recognizes, and save an accepted correction in a replayable model.

## Start here

Python 3.9+ on a filesystem supporting hard links. The CLI, tests and included models use only the standard library. From this directory:

```sh
python3 reed.py inspect evidence/workshop.model.json sealamp -k 2
```

The initial result ranks **seal amp** first (53.982% of the model's mass). **Sea lamp** comes second (40.486%). The count and log weight beside each token show where the difference comes from. The remaining 5.532% belongs to other legal paths. Unseen characters are individually labeled in the output.

## Train and correct

Use a new output path at each step. Existing files accept byte-identical retries. Include `--json` on an inspection for machine-readable paths and zero-based, half-open character offsets.

```sh
python3 reed.py train data/workshop.txt --out my-model.json
python3 reed.py inspect my-model.json sealamp -k 3
python3 reed.py correct my-model.json sealamp 'sea lamp' --id field-001 --out accepted.json
python3 reed.py inspect accepted.json sealamp -k 3
python3 reed.py train data/workshop.txt --replay-from accepted.json --out rebuilt.json
cmp accepted.json rebuilt.json
```

After one accepted observation, **sea lamp** leads at 57.252%. The base counts and correction ledger travel together in the new JSON. Each correction ID identifies one weighted observation. Reusing it with identical content is idempotent. Reusing it with different content fails. Corrections add corpus evidence globally and can change other strings' rankings. A corrected spelling can introduce an entirely new vocabulary item. Optional `--copies N` adds N observations, with a default of 1. Old model files retain their former results. Preserve the original UTF-8 training file to replay from scratch.

A corpus uses whitespace between words. Input to inspection must have no whitespace. Case, punctuation, Unicode composition and other characters are literal. Use consistent conventions when training and inspecting. Character offsets count Python Unicode code points.

## Scoring and uncertainty

With N observed tokens, a known word has weight count/(N+1). An unseen one-code-point token uses the shared unknown class with weight 1/(N+1). Every position can therefore be covered. The decoder creates only one edge for each observed spelling, including known singletons. Log weights add along each path. A trie finds possible words; a suffix dynamic program keeps the k highest-weight completions (1 ≤ k ≤ 100) and backpointers. At an equal computed score a shorter first edge precedes a longer one, then suffix rank resolves the tie.

A second recurrence sums the weights of **all** legal paths through the same lattice in log space. Each reported share is a path weight divided by that total. Increasing k reveals more paths without inflating the share of an individual path. The unknown class scores all unseen single characters equally. Shares describe this model's preference for a fixed spelling. Their relationship to a human's intended meaning has not been calibrated. A novel name can get split into many tokens even when the decoder appears certain.

## Find boundaries worth reviewing

```sh
python3 reed.py review evidence/workshop.model.json data/review-list.txt --limit 4
python3 reed.py inspect evidence/workshop.model.json sealamp --boundaries -k 2
```

Supply one unspaced spelling per line. The queue ranks each spelling by the binary entropy of its most disputed interior cut. Zero bits means the model's paths agree. One bit means half the mass places a cut there. Line numbers point back to the input. `--json` retains the raw spelling and numeric shares. For a one-character spelling the focus is null. The unknown-character column counts fallback tokens in the leading path, including those in spellings where entropy is low.

For **sealamp**, 45.958% of the mass places a cut after **sea**, so the queue shows offset 3. A forward pass sums all paths to each offset. Multiplying this prefix mass by the suffix mass and dividing by the total spelling mass gives the cut share, independent of the number of displayed paths. The two neighboring positions can both be boundaries in one path. Review the competing splits before recording a correction using the command above. [Queue output](evidence/review-queue.txt) · [Full boundary table](evidence/ambiguity.txt)

On the 387 held-out book lines, the 25 highest-priority lines contained 22 actual segmentation errors. Reviewing the first 25 in file order encountered 16. The highlighted cut itself disagreed with the original spacing in 13 of the 25 priority lines. This is one retrospective comparison on a single text with a review budget of 25. Reproduce it with `python3 evidence/check_queue.py`. [Observed counts](evidence/queue-heldout.txt)

## Held-out evaluation

```sh
python3 reed.py train data/train.txt --out alice.json
python3 reed.py evaluate alice.json data/heldout.txt -k 3
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

The held-out passages are the final two chapters of *Alice's Adventures in Wonderland*. The first ten chapters alone train the model. Original normalized word breaks provide ground truth. Both methods receive the same joined spellings and vocabulary. Longest-match always takes the longest known prefix, with the same character fallback.

| Decoder | Correct boundaries | Extra | Missed | Precision | Recall | F1 | Exact lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unigram | 3,564 | 1,054 | 78 | .772 | .979 | .863 | 159 / 387 |
| Longest-match | 3,419 | 1,452 | 223 | .702 | .939 | .803 | 116 / 387 |

Gold appeared in the top three on 169 of 387 lines. Every saved evaluation identifies the exact canonical model, base corpus, correction count and held-out file by digest where applicable. Counts pool internal boundaries across lines, excluding start and end. An undefined metric appears as JSON null. The 328 unseen gold tokens help explain the high number of extra cuts. These figures cover a single normalized book and edition. [Corpus provenance](data/README.md) · [Full results and error examples](evidence/heldout.json)

## Why this workflow

A developer described roughly a thousand concatenated labels whose case and punctuation provided no break cues. WordNinja describes a related database-name workflow and reports requests for custom language models. A trainee facing two readings can inspect the evidence and preserve a domain correction. [Original request](https://stackoverflow.com/questions/195010/how-can-i-split-multiple-joined-words) · [WordNinja](https://github.com/keredson/wordninja)

| Prior work | Capability observed | Choice in Reed Lattice |
| --- | --- | --- |
| Norvig's *Natural Language Corpus Data* | Memoized best segmentation with a product of word probabilities and a length penalty for unknown words | Return ranked alternatives and use explicit one-character unknowns. [Chapter](https://www.norvig.com/ngrams/ch14.pdf) |
| WordSegment | Distributes curated lowercase unigram and bigram frequency data and offers a batch command | A supplied corpus defines vocabulary and preserves its exact spelling. [Project](https://github.com/grantjenks/python-wordsegment) |
| WordNinja | Supports custom gzipped lists ordered by frequency and returns a split | Train directly on spaced observations and carry an auditable, replayable correction history. [Project](https://github.com/keredson/wordninja) |

[Stage notes](STAGES.md) · [Final verification transcript](evidence/v3-validation.txt) · [Final artifact digests](evidence/v3-sha256.txt)
