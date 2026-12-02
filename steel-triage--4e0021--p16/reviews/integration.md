# Input plausibility and operator workflow

The batch controller /root tested the archived V1 project at `93edb0227668d52384546c749cf17d6aac8d4e02`. The controller did not implement the model or queue. A separate reviewer owns the independent disposition.

The fresh `demo.py` run trained on the pinned archive, suggested 222 of 389 test observations and returned macro-F1 0.6938309038. Loading the same 12 records twice produced 12 additions then 12 unchanged rows. Two review revisions survived separate processes and a 12-row CSV export.

**Reproduced issue.** In held-out row uci-1183, exchange X_Minimum and X_Maximum, leaving the remaining 25 measurements intact. The resulting bounding box begins at 1078 and ends at 1065. Calling predict with the published model returned action suggest, Bumps probability 0.7509605815591032 and no reason flags. Repeating the swap for the 389 held-out rows resulted in 214 suggestions. Independent per-column range checks miss contradictory pairs. A plausible operator action is to defer a physically impossible box with a named diagnostic and preserve the input for correction, or reject it explicitly before storing a score. Check X and Y equality/ordering and luminosity bounds against the raw data before adopting specific constraints.

The acceptance rate and accuracy of the global cutoff can vary by fault class. A case-level contribution table explains a score but cannot establish the per-class coverage of the gate. Derive counts and empirical uncertainty from frozen held-out predictions, and avoid retuning on those outcomes.
