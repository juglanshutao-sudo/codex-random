# V1 validation protocol · 2026-12-02 UTC

Engineering conformance experiment for the offline model. Freeze these challenges before inspecting the V1 outputs. The V0 hand case has already established that two labels can be necessary.

1. Produce a deterministic corpus of 160 synthetic nights (seed = row number, 0 through 159). Use 3–7 targets, 0–3 unsorted windows, integer priorities, clustered or dispersed positions including longitude wrap and high latitudes. Compare the entire optimum and each omitted target's best forcing route to direct enumeration of all ordered subsets. Replay every selected route. The pass threshold is zero objective, witness and omission disagreements.
2. Include a controlled trap in which priority-first selects a long observation but two conflicting short ones together earn more. Evaluate the same greedy rule on the random corpus, reporting ties, losses and raw scores. This distribution does not estimate operational demand.
3. Exercise dense all-reachable manifests with 8, 10 and 12 distinct targets to measure growth in labels/time. Limits are explicit, and reaching the resource cap is a recorded outcome. These timings depend on the machine.
4. Reopen and replay a saved schedule. Mutate its time, resource, order, window and omission claims. Check empty nights, touching but separate windows, zero distance/budget, duplicate IDs, malformed inputs, antipodes, longitude wrap, poles and numeric boundaries.
5. Cross-check the vector-form angular charge on fixed and random coordinates with an independently written spherical inverse formula. The schedule oracle shares the normative quantized distance function: a floating-point expression at a rounding boundary cannot define portable bitwise equality between trigonometric formulas.
