# Label Council

An offline workbench for a dataset editor who has several categorical judgments per item and a small set of adjudicated labels. Fit a multiclass Dawid–Skene model, compare individual readers' evidence, correct the decision, and export a complete table. The entire workflow runs on Python 3.10+ with its standard library. Tested on CPython 3.12.14 on Linux. No services, credentials, model downloads, or per-call charges.

## Use the included collection

Run from this directory. The example contains 16 invented catalogue cases judged by four anonymous readers. Start with an existing fitted snapshot to see the competing labels immediately.

```sh
python3 council.py queue demo/base.json --limit 5
python3 council.py explain demo/base.json A12
python3 council.py worker demo/base.json rail
```

Item A12 has two votes. The model assigns 0.562 to *letter* and 0.327 to *brief*. Reader snipe contributes −0.752 to the log odds of letter over brief and tern contributes +1.164. The fitted prevalence adds +0.130. The accession note identifies the document as a brief. Save the editorial decision in a new snapshot and reopen it in a separate command.

```sh
d=$(mktemp -d)
python3 council.py fit demo/votes.csv "$d/base.json" --anchors demo/anchors.csv
python3 council.py bind "$d/base.json" A12 brief "$d/reviewed.json" --reason "Accession register identifies the executive brief; cover letter filed separately."
python3 council.py explain "$d/reviewed.json" A12
python3 council.py history "$d/reviewed.json"
python3 council.py export "$d/reviewed.json" "$d/decisions.csv"
```

The stored correction includes the reason, previous binding and previous posterior in vocabulary order. Each correction refits all items and reader parameters against the full set of binding labels. Correct an earlier adjudication by repeating `bind` with another label and a new destination. Initial and reviewed snapshots, field note and final CSV are in [demo](demo). Recorded queue, explanation, binding and matrix are in [evidence](evidence).

## Bring judgments

UTF-8 CSV requires the header `item,worker,label` in this order. Use one row for each distinct item–worker pair. Whitespace at field boundaries is removed. Repeated observations from the same worker on the same item are rejected, including identical duplicates. Optional anchors have header `item,label` and refer to distinct items present in the votes. Omitted workers are missing observations. Specify `--classes brief letter memo` to supply the vocabulary explicitly, include absent categories, and choose how exact ties are broken. The default sorts observed vote and anchor labels by Unicode code point.

`summary` lists worker counts, overlap components, per-component anchors, class prevalence and convergence. `queue` shows unadjudicated items by smallest difference between the top two probabilities. `explain` reports the closest pair under fitted vote evidence and marks margins ≤0.05. Bound items have a point-mass final posterior. Their vote evidence uses parameters already conditioned on the binding, so it is an in-sample diagnostic. `worker` reports rows for latent classes, columns for reported classes, observed counts and posterior-weighted support. Export headers use `p:<label>` for each class.

Snapshots contain raw votes and editorial reasons in plaintext. Their checksums detect accidental changes. Output commands create new files using atomic no-replace publication on local filesystems with hard-link support. Retain revisions you need. The snapshot contains all input needed to reproduce its fit. Use `python3 council.py --help` for the command list.

## What is fitted

Initialize each unbound item from its add-one-smoothed vote frequencies. The M-step estimates class prevalence and per-worker true-class-by-observed-class confusion matrices from expected counts. A positive pseudocount is added to every cell before normalization. In MAP terms the symmetric Dirichlet parameter is pseudocount + 1. The E-step normalizes the log class prevalence plus a sum of log conditional probabilities using log-sum-exp. Anchored rows stay one-hot throughout. The fit stops when the largest posterior change is at most 1e-7 or after 200 updates. The snapshot preserves the regularized objective trace and reports whether the convergence criterion was reached.

The implementation assumes each worker's behavior is stable and their judgments independent conditional on truth. Disconnected components, sparse classes, poor anchors, and shared sources of error can make a posterior unreliable. Without anchors the class orientation can be ambiguous. The single deterministic initialization can reach a local optimum. Memory scales with worker confusion matrices, item posteriors and the number of observed votes; per-update time scales as O(votes × classes + workers × classes²).

## Reproduction and observed results

```sh
python3 probe.py
python3 -m unittest -v
d=$(mktemp -d)
python3 evaluate.py "$d/results"
diff -rq evidence/evaluation "$d/results"
```

The evaluation generates truth before votes, fits on vote overlap with 12 anchor items, then scores the other 138 cases per run. Each row below pools three fixed seeds and 414 scored items. Plurality probabilities use add-one smoothing; this limits their maximum in the synthetic collection. Read probability-score comparisons with that baseline in mind.

| Worker regime | Plurality accuracy | EM accuracy | Plurality NLL | EM NLL | EM errors at ≥0.95 |
|---|---:|---:|---:|---:|---:|
| Good | .961 | .959 | .494 | .110 | 1 |
| Class-specific confusion | .710 | .959 | .862 | .123 | 1 |
| Systematic adversaries | .601 | .981 | 1.002 | .073 | 1 |
| Copied judgments | .565 | .548 | .746 | 4.555 | 182 |

In the copied regime, seed 17, obj-002, the two independent readers both supplied the actual label *memo*. Three reports from the shared source said *letter*. EM assigned 0.99863 to *letter*. Duplicates from distinct worker IDs can therefore defeat the model even while it reports convergence. These results describe the synthetic design. Real annotation performance has not been measured. [Protocol](EVALUATION.md) · [per-seed scores](evidence/evaluation/runs.csv) · [complete predictions](evidence/evaluation/predictions.csv) · [pooled scores](evidence/evaluation/pooled.csv)

## Development record and provenance

- **2026-12-02 · V0.** Ran `python3 probe.py` on two readers and 15 anchors. A hand-derived posterior of 36/38 for a systematic cyclic mapping matched the executable calculation. [Raw result](evidence/v0.txt)
- **2026-12-02 · V1.** Completed fitting, explanations, immutable correction snapshots and CSV export. Reloaded the six-anchor sample, corrected A12, and exported 16 cases. Seven tests exercised exact matrix orientation, posterior arithmetic, hard anchors, severe sparsity, duplicate rejection, trace behavior, ties and persistence. All 12 evaluation fits converged. [Tests](evidence/tests.txt) · [export](demo/decisions.csv)
- The planned workflow and specific reference comparisons are in the [design charter](DESIGN.md). The original algorithm, open implementation documentation and observed task-quality workflow informed this project. The classic article's dataset and external implementation code were not used. [Dawid & Skene (1979)](https://doi.org/10.2307/2346806) · [Crowd-Kit](https://crowd-kit.readthedocs.io/en/latest/classification/#dawidskene) · [Label Studio](https://docs.humansignal.com/guide/quality.html)
- Original Python source, invented catalogue notes, synthetic data and outputs were created for this project. Project development used the Python standard library, unittest and a command-line shell. [MIT license](LICENSE)

### Inspect agreement before trusting a concentrated posterior

Run `python3 agreement.py demo/base.json --min-overlap 3`. Each pair is compared on the same jointly labeled items. The expected count shuffles one worker's labels over those items while preserving both marginal label counts. A second comparison uses only anchored items, shuffling within each true class that contains at least two jointly rated items. Its support count shows when this comparison is thin. High agreement can also arise from genuinely clear items. These diagnostics justify inspecting provenance, and cannot establish copying.

- V2 independent review identified a protocol error. Four workers in the copied-source generator reuse the shared vote. The protocol now names their IDs; the twelve fitted evaluations retain the original data.
- V3 the batch lead implemented the pairwise overlap diagnostics. All six pairs among the four dependent readers agree on every jointly rated item in seed 17. The test suite checks an example where perfect marginal agreement becomes entirely expected after conditioning on the anchor class. [Demo pair counts](evidence/pair-agreement.json) · [Copied-source example](evidence/copied-pair-agreement.json)
