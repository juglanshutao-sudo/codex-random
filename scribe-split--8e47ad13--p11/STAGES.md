# Development record

## V0 · Is a short counter-signal enough to invent a handoff?

Before using any historical test essay, compare independent and sequence decoding on a deliberately tiny alternating-style fixture with a short ambiguous bridge. A viable primitive must learn its scores from two labeled samples, assign distinct sustained blocks to their expected writers, and allow a sufficiently large switch cost to suppress the handoff. It must show positive finite probability for unseen characters. This probe tests decoder mechanics, not attribution accuracy.

For a separate editorial demonstration, preselect Federalist essays before scoring. Train on Hamilton 1, 6, 8, 11 and Madison 10, 14, 37, 39. Hold out Hamilton 7, 12 and Madison 38, 40. Select up to eight body paragraphs per training essay and four per held essay, skipping passages under 180 printed characters. Evaluate paired equal-length artificial manuscripts, independent decoding and a fixed-author baseline on exactly the same passages. Also test alternating and single-author layouts. Preserve weak or negative results.

V0 outcome: penalty 0 yielded A/B/A/B/B; 6 yielded A/A/A/B/B; 10000 yielded a single block. Unseen 雪 returned finite log likelihoods. Script and raw output are tests/probe.py and evidence/probe.json. This justified a sequence option but left real-document behavior open.

## V1 · An editor can train, locate and record a judgment

Implemented reusable trained models, Viterbi segmentation, per-author bpc scores, immutable model predictions with a revision history, reload/export and a scored public-domain document split. verify.sh rebuilt evidence and checked exhaustive small-path optimality, uncertainty, held-out overlap and invalid inputs. The deliberately fixed parameters missed 2/2 block boundaries despite 13/16 correct labels. A review needs to distinguish which positions deserve close reading. Public corpus excerpts and artificial ordering are identified separately in the README.
