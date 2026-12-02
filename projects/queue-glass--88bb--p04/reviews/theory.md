# P04 independent methods and prior-work review

Reviewer `/root/history`, 2026-12-01. I did not implement Queue Glass. I read the proposal, original protocol, simulator, experiments, test cases and result tables. I ran the shipped CLI and tests, then wrote a separate checker using Python’s standard library without importing the project.

## Scope, comparators and sources

The finite experiment compares a work-conserving nonpreemptive FCFS queue with estimated-size priority and a ready-set shortest-job policy given true service sizes. This is appropriate for the stated question. With release times, knowing the sizes of ready jobs gives the latter comparator no knowledge of future arrivals. The description appropriately calls it a reference. The fixed proposal predates the output according to the supplied local files. The current protocol preserves that entire original and labels its appended tail-threshold study as exploratory. I did not verify an independently timestamped public preregistration.

I opened the Dagstuhl publication record, the arXiv abstract and the Carnegie Mellon paper. Mitzenmacher analyzes how joint actual and predicted service sizes affect scheduling. Dell’Amico et al. study estimation error and service-size skew on synthetic and real traces. Bansal and Harchol-Balter analyze slowdown and fairness in preemptive SRPT and processor sharing. The original proposal identifies the differences in discipline and workload. These papers provide context for a reproducible finite experiment. [Mitzenmacher](https://doi.org/10.4230/LIPIcs.ITCS.2020.14) · [Dell’Amico et al.](https://arxiv.org/abs/1403.5996) · [Bansal and Harchol-Balter](https://www.cs.cmu.edu/~harchol/Papers/Sigmetrics01.pdf)

## Independent checks

- `python -B -m unittest -v test_queue.py` ran six passing tests. The three-job reversal CLI and hand calculation agreed. FCFS and true-size SJF finish at 1, 2, 11, with mean flow 14/3. Reversed estimates give finishes 9, 10, 11 and mean flow 10. The finite 64-short-job test delays the long job until time 64 and then drains.
- A separately written list-based scheduler reconstructed all 1,200 dispatch IDs, starts and finishes on the 400-job representative trace and all six metrics under each policy.
- From the 1,080 seed-policy rows I independently recovered all 96 paired differences of means, both raw means, and both endpoints of every 2,000-resample interval using the documented nearest ranks and RNG seed. All long-job denominators were positive and all saved ratios agreed with the respective count pairs.
- The grid’s closest pointwise nonzero-sign limits are −0.25 and +0.25 for each condition. All three intervals at r=0 cover zero. At r=.5, mean-flow differences were −0.544, −4.823 and −8.304 in single-60, single-90 and batch-90 order. Long-job waiting risk moved by +2.58, −10.04 and −16.00 percentage points. Pointwise intervals across this grid do not provide simultaneous confidence for a selected crossing or establish a unique threshold.
- At r=0, the independently generated priority is independent of each unserved job’s service time. Conditional on the arrival trace, the next selected job has an independent draw from the same service distribution under either discipline. The dispatch-order service sequence therefore has the same law. A work-conserving server then has the same queue-length process in distribution, hence the same expected area under the number-in-system curve, or expected total flow. This applies to the finite empty-to-empty experiment, including simultaneous batches. The paired differences need not be zero per seed. I suggested documenting this analytic baseline as a post-protocol explanation.

## Findings

The primary experiment and the archived numbers support the stated finite comparison. No numerical or methodological blocker found in the reviewed version. The report should identify the long-job fraction as an unweighted mean of within-seed ratios, keep the 10-time-unit and long-size cutoff explicit for custom workloads, and reserve causal or universal threshold claims. The literature provides no basis here for a claim about infinite-stream starvation or production workloads.

## Versions inspected (SHA-256)

```text
e80403f92b1ac9ad9158aa496d1ac1b2d8fe36148bbac2e11bc1afddf521df73  original proposal
605d2882fa6aae1870d4e08a2951dd50018d22e423276683d84b77469fffc239  original protocol
f5e3e56de856b39684c16bff4f5e2d6b4c879a01131a3880a2018aba19115260  PROTOCOL.md including exploratory appendix
357ff73953da1c42ccfdb1bd0068621656aea9f85fc653a91aa5264107ad08c2  queue_glass.py
1abeb05fa5b23c14fedcac3f03a6c99cfbf893e908cf55b3d3a8f714a0e8f2f8  experiment.py
9450101cfb026127140389139ef0739b8426a2a7368f0219835089581542cd3e  test_queue.py
88dbf6177bce159a8c9afdc545eacd4c5436050a86d9be7e0b2049719bcbdb69  evidence/seeds.csv
290f614967d71a69317efb90d2bed3e6da4ba056bb81e15a7473c0ba616e7aaa  evidence/paired.csv
5dd7e3e50fa1d5ed053868574b19c6711fc6e1f6dd9ec329a69b85513b4396ba  evidence/sample-events.csv
d31239b25d8a74aad90db35cc331c4ecb8acf24727f36be02d2dfad2497057bb  evidence/sample-metrics.json
6b673db061858787fa25c83c8d7524deaa7a8adb53cdff5024e061961c2a1cd3  examples/reversal.csv
14abe2c6a59546a7a3b9575fa37e629cce0c2bed64ed0a6e5765eb4db8fdf6b9  examples/sample.csv
```
