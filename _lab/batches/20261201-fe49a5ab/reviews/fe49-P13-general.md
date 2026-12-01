# P13 V1 independent CLI, model and evaluation review

Reviewed c2090ce, extracted using `git archive c2090ce relevance-desk--fe49a5ab--p13` into /tmp/fe49-p13-p02. Reviewer /root/p02 was not involved in P13 development. Linux, CPython 3.12.14, SQLite, 2026-12-01 UTC. All runs used the extracted copy and temporary databases.

## Checks

- `python -B -m unittest -v` passed 5/5. Used `desk.py new creek.db examples/records.csv bank`, `rank --json`, and `show r1` in separate CLI processes. Saved judgments r1 relevant, r2 nonrelevant, copied the closed database and reopened by the new path. Six eligible records remained, r3 rose from rank 3 to 2 and the six scores equaled the sums of their contributions within 1e−14. Replayed revision 0 byte-for-byte against initial JSON; cleared r1, inspected the three-revision history including original notes.
- Re-ran `python -B benchmark/evaluate.py --pairs ranks.csv > metrics.csv` in a scratch path. Both files matched the captured evidence. Independently computed mean precision across the positive ranks and fraction of positives in top 20 from 1,698 distinct held-out keys: macro AP 0.14087010 → 0.18608623 and R@20 0.23545455 → 0.28696970.
- Inspected fold construction, vector fit, label selection and metrics. Training and held-out normalized-title keys are disjoint. IDF and inspected top twenty are selected solely from each training fold; only the held-out metrics and rows use held-out judgments. Macro aggregation and metric names match. The query, split rule and one available labeled screening topic limit these comparisons. The evidence does not establish transfer to other review questions or an increase in reviewer productivity.

## Issue requiring retest

**Medium — matching term absent from the displayed source excerpt.** `model.terms` normalizes the full text before tokenizing. `desk.excerpt` instead tokenizes raw text before normalizing each match. An imported long text ending in e + combining acute shows this conflict.

Created a two-row CSV with schema id,title,text,source. First row n1, Notebook, `"plain "*80+"cafe\u0301"`, log. Second n2, Unrelated, plain, log2. Ran `new nfkc.db nfkc.csv café` and `rank nfkc.db --limit 1 --json`. For n1 the only contribution and entire score were café = 0.2449687967249802; the bounded excerpt starts at “Notebook” and ends in repeated “plain”, omitting the sole match at the document end. This breaks source-traceability in the default ranking, despite the complete text being available through show. Match normalized tokens with source-coordinate spans (or transparently present normalized excerpts), retaining original text in show; add a regression that checks the excerpt contains the contributing word when compared under the model's normalization. P13 owner handles corrections; independent reviewer should rerun this witness.

Core numerical results reproduced. Source evidence defect pending independent retest.
