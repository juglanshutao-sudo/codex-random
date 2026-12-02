# Experiment plan

One nonpreemptive link transmits one byte per time unit. Equal weights, infinite FIFO queues, free scheduling decisions, explicit flow labels. A flow is eligible on arrival. A service window counts every byte transmitted before its end, including the transmitted part of the last frame. Repeating the same arrivals and labels across policies controls offered load.

**V0 decision.** With saturated 100 and 1,000 byte packets, Q=1,000 and a common 22,000 byte-time window, absolute deviation of the first flow from one-half must improve by at least 0.25 under DRR relative to one-packet RR. Failure invalidates the core accounting prototype.

**V1 primary outcome.** For independent seeds 0–23, two persistently backlogged flows draw sizes uniformly from [80,160] and [900,1500] respectively. Randomize first activation and keep it fixed within a pair. At byte-time 96,000 and Q=1,500, define error as the absolute shortfall or excess of the small flow's share against one-half. Reject the claim of consistent material improvement if even one paired difference (RR error minus DRR error) falls below 0.20. Report every seed and the median and range of paired effects.

**Negative control.** Two saturated flows with fixed 1,500-byte frames and Q=1,500 must produce identical packet orderings. **Secondary experiment.** A sparse FIFO emits bursts while two large backlogs persist. Measure each burst flow's p95 queue wait over all arrivals during the observation window, following them until dispatched. Report signed, paired changes without a directional hypothesis. Total bytes after draining equal arrivals for both policies and cannot establish service fairness. Results concern the specified simulator and generators.
