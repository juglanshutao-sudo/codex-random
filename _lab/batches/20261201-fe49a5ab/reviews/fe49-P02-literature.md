# P02 V1 independent problem and literature review

Reviewer /root/p07, 2026-12-01 UTC. Reviewed c8cb883cf30f38c9c626a8b8ce5c64fb740f0017, calibridge--fe49a5ab--p02, from a git archive extracted under /tmp. Linux, CPython 3.12.14. Review limited to question, literature, novelty, endpoints and scope.

## Reproduction and observations

```sh
git archive c8cb883 calibridge--fe49a5ab--p02 | tar -x -C /tmp
cd /tmp/calibridge--fe49a5ab--p02
python calibridge.py run --out /tmp/fe49-p02-literature-replay
diff -qr /tmp/fe49-p02-literature-replay evidence/main
```

The four files matched byte for byte. Stable, 1024, PAV minus identity yielded −0.011568335367370229 with upper endpoint −0.011350950133195597. Stable at 32 gave +0.018847892384272646. The single primary Brier comparison is falsifiable and supported for this simulation. The comparison is about risk of predicting binary labels, conditional on a score distribution, loss and extension rule. The age of a labeled sample or performance in a real deployment was not tested. The project claims no new calibration theorem or algorithm.

## Primary references actually opened

- The scikit-learn guide §1.16 opening and §1.16.3.2 describe the reliability/resolution distinction, isotonic least squares, small-sample overfitting and ties. Its approximate 1000-sample comment compares against sigmoid. It does not establish a universal identity crossover. [Guide](https://scikit-learn.org/stable/modules/calibration.html)
- Gupta and Ramdas (ICML 2021), PDF p1–2 and p4 §2.1. Calibration is defined by conditional label frequency for each output. The paper analyzes equal-mass bins and validity diagrams. Its coverage guarantee does not transfer to P02's prespecified equal-width bins. P02 documents this accurately. [Paper](https://proceedings.mlr.press/v139/gupta21b/gupta21b.pdf)
- Park et al. (AISTATS 2020), PDF pp1–2. Their importance weighting under equal conditionals assumes overlap of support. P02 separates changing score mass from changing label laws. It does not test the paper's adaptation algorithm and does not claim to do so. [Paper](https://proceedings.mlr.press/v108/park20b/park20b.pdf)
- Ovadia et al. (NeurIPS 2019), authors' abstract, establishes prior large-scale benchmark work under shift. The project correctly limits its contribution to an inspectable discrete simulation. [Abstract](https://papers.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html)

## Findings

1. **Medium, endpoint interpretation.** The README's opening “更可信的概率” and calibrator framing can be read as answering a reliability question. The three CSV metrics do not isolate reliability, although the README correctly notes this at the end. A concrete witness under the project's own stable law: predict 0.5 everywhere. Its exact calibration error is zero as mean q is 0.5, while its Brier regret is 0.029982, larger than the miscalibrated identity’s 0.013325. The primary Brier comparison stands. Put this distinction beside the primary result, or add exact squared reliability by grouping equal fitted outputs and computing the conditional q within each group. A regression case for the constant predictor makes interpretation reproducible.

```python
s = [(k+0.5)/41 for k in range(41)]
q = [0.2+0.6*x for x in s]
print(sum(q)/41, sum((x-.5)**2 for x in q)/41,
      sum((x-y)**2 for x,y in zip(s,q))/41)
```

2. **Low, ordering evidence.** `git log --oneline c8cb883 -- calibridge--fe49a5ab--p02` showed only c8cb883, containing both design and outcomes. It establishes a documented main hypothesis but cannot by itself timestamp the design before outcome inspection. Qualify “预先指定” with its provenance or retain a verifiable earlier planning artifact. Independent confirmation on a fresh set of seeds would strengthen this point without changing the original analysis.

Disposition: within-model Brier hypothesis supported. Recheck the two scope/provenance points after author revision.
