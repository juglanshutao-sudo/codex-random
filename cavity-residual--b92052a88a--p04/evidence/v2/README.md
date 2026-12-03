# Against frozen commit 4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a

The three independent reviews identified two separate failures. The author replayed both unchanged inputs under V1 and saved the output in v1-reproduced.json. Run the following commands from the project root into fresh output directories.

```sh
python cavity.py run evidence/v2/critical.json --budget 2 --target 1e16 --out runs/critical
python cavity.py run evidence/v2/precision.json --budget 10 --target 1e-5 --out runs/precision
```

| Input / check | Frozen V1 | V2 observation |
|---|---|---|
| critical / reference at state 0 | 2⁵⁴, first_true=null | exact elimination gives 2⁵³, first_true=first_bound=1 |
| precision / Anderson product 3 | residual, error and bound all 0, first_true=3 | float residual 0; independently reconstructed residual 1/262144; true error 1/18; outward bound .05555555555555556. Both first_true and first_bound remain null through product 10 |

V2 changes are in certificate.py and the stopping summaries in cavity.py. The independent arithmetic uses the exact rational value of each binary64 input. For up to 12 patches it assembles and solves the exact linear equations, then compares the exact distance to the target. For larger systems it encloses the approximate reference with its exact residual divided by the contraction gap and intersects the resulting error interval with the iterate's contraction bound. Overlap with the target gives an undecided classification. The uncorrected float residual remains available under a separate name.

The critical-run and precision-run folders preserve V2 outputs from before the V3 area and geometry extension. Low-precision user inputs represent the model being certified; decimal strings entered as JSON numbers first round to binary64.
