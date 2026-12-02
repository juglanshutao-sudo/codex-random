# P01 independent final retest

Reviewer /root/p07. Owner /root/p01. Reviewed f1025c9dcbe6d269b33a9c89f20b5cb7b0676840 on 2026-12-02. A path-scoped diff against the requested commit was empty. Q1 repair and the new traffic calculation pass.

Commands executed from the project:

~~~sh
d=$(mktemp -d)
python bloom_orchard.py study --seeds 1 --queries 1 --output "$d/custom"
python bloom_orchard.py study --output "$d/main"
python traffic.py --output "$d/main"
diff -ru evidence "$d/main"
python -m unittest discover -s tests -q
~~~

The single-observation run labeled the design exploratory, gave null paired intervals for H1 and H2, and null support for all three hypotheses. The full run labeled the design preregistered and reproduced all three verdicts. H1 and H2 paired excesses were 0.9429931640625 and 24.29046630859375 percentage points. H3 finite and naive errors were 0.372236 and 25.178819 points. All five evidence files reproduced byte for byte after both study and traffic had run. Six tests passed.

I also ran an independent Python implementation of the BLAKE2b routing and enumeration using sets of bit offsets instead of the project's bitmap class. For each of the 16 seeds, I hashed 1024 distinct members and 8192 disjoint negative keys, built 128 sets, enumerated accepted and attempted negative queries in the two strata, and computed the mean of the fourth power of each block's occupied fraction in each stratum. For all 80 per-seed rows, the integer counts agreed exactly and the independently mixed empirical and conditional values agreed within 1e-15 absolute. All five summaries equaled their corresponding per-seed means. Hot-query shares 0/25/50/75/100% gave estimated FPRs 0.1897/9.3105/18.4314/27.5522/36.6731%; occupancy-conditioned predictions were 0.1852/9.3397/18.4942/27.6487/36.8032%.

Minor documentation finding: the initial README quickstart diffs the entire evidence directory immediately after only the study command. The added traffic files require the traffic command too. The two-command recipe above is verified. Owner should insert the traffic command before the diff. No research result is affected.
