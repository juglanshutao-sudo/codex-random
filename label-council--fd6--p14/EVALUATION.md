# Evaluation protocol · 2026-12-02

Run 4 regimes × seeds 17, 29, 61. Each run generates 150 anonymous objects with three latent categories of prevalence 0.50/0.30/0.20, and six annotators with incomplete coverage. Twelve stratified adjudicated items (four per category) establish class orientation. All remaining known labels are held out from fitting, including initialization and stopping. Their *votes* are available during inference. This is transductive adjudication of shared items. It does not measure generalization to unseen workers or future items.

Compare a pooled-plurality decision (fixed vocabulary order breaks ties), with posterior probabilities from class vote counts plus one, against gold-constrained smoothed Dawid–Skene (one pseudocount, maximum 200 updates, stopping tolerance 1e-7). Report accuracy, macro F1, mean negative log-likelihood in nats, Brier score (sum over classes), and mistakes at model probability ≥0.95. Record each item and the observed evidence. Run diagnostics on an independent fixed demo and an explicit disconnected graph.

- Good workers generally report the latent category.
- Confused workers have heterogeneous class-specific, directional errors, including two cycling workers.
- Adversarial workers include three systematic inversions/cycles.
- Copied workers include four annotators who all copy the same unreliable source (workers 2–5) alongside two independent readers (0 and 1). Copying violates conditional independence and is deliberately retained.

All items and identities are synthetic. Accuracy superiority is not required. Inspect confident errors, including those for which plurality and EM agree. Keep all seeds. The generator defines oracle truth before annotations; it shares no fitting code.
