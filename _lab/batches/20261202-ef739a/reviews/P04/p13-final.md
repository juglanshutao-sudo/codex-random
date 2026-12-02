# P04 final independent recheck by P13

Frozen checkout `da48cfea` (all four projects from one fresh git archive; CPython 3.12.14 on Linux). Unit suite: Ran 9 tests in 0.188s OK. The four project replications ran concurrently on this host.

Fresh paired.jsonl and ablation.json reproduce byte for byte. A second fixture scales one difficult packing to capacities 4095,4096,4097 and 10^100. An independent sorted-load-multiset oracle yields optimum 4 in all four cases. Bounds are valid under budgets 0,1,4 and 10000. Above the 4096 cutoff the residual and classic result fields agree exactly and both visit 12 nodes, demonstrating the prescribed fallback. Below or at the cutoff residual search visits 3 and 2 nodes respectively. No blocking finding.

## Commands from the repository root

```sh
work=$(mktemp -d)
review="$PWD/_lab/batches/20261202-ef739a/reviews/P04"
git archive da48cfea -- shelf-pressure--ef739a--p04 | tar xf - -C "$work"
cd "$work/shelf-pressure--ef739a--p04"
python -B -m unittest -v
python -B supplementary.py --out ../packrun
python -B "$review/p13_final_check.py"
```

## Independent fixture output

```text
capacity 4095, exact 4, classic/residual nodes 12/3
capacity 4096, exact 4, classic/residual nodes 12/2
capacity 4097, exact 4, classic/residual nodes 12/12
capacity 10000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000, exact 4, classic/residual nodes 12/12
```

## Reviewed SHA-256

```text
c213c637819f2b90e515db7d35827057d3dcda1d6671980602a943c3895a0ac6  shelf.py
8afa5c7550202fdb4f2ef534c063ac538db7d4973927d36f86a5a08dfced38e5  supplementary.py
a52bbb056b9cf6e0bf6b32088e8db72771a1ceb9f1e230b8fe903aefa9e7edc1  evidence/followup/ablation.json = rerun
30aa14213f5f3b1591da2570fd438796b31adecb808589bd5d9700dd4b2638fe  evidence/followup/paired.jsonl = rerun
8fbf7329f7c32d8b45d43cef2f9c5f465acb6d4601fe6b9ba3ccac085827447a  independent p13_final_check.py
```
