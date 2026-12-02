# Development record

## V0 · Is a short counter-signal enough to invent a handoff?

Before using any historical test essay, compare independent and sequence decoding on a deliberately tiny alternating-style fixture with a short ambiguous bridge. A viable primitive must learn its scores from two labeled samples, assign distinct sustained blocks to their expected writers, and allow a sufficiently large switch cost to suppress the handoff. It must show positive finite probability for unseen characters. This probe tests decoder mechanics, not attribution accuracy.

For a separate editorial demonstration, preselect Federalist essays before scoring. Train on Hamilton 1, 6, 8, 11 and Madison 10, 14, 37, 39. Hold out Hamilton 7, 12 and Madison 38, 40. Select up to eight body paragraphs per training essay and four per held essay, skipping passages under 180 printed characters. Evaluate paired equal-length artificial manuscripts, independent decoding and a fixed-author baseline on exactly the same passages. Also test alternating and single-author layouts. Preserve weak or negative results.

V0 outcome: penalty 0 yielded A/B/A/B/B; 6 yielded A/A/A/B/B; 10000 yielded a single block. Unseen 雪 returned finite log likelihoods. Script and raw output are tests/probe.py and evidence/probe.json. This justified a sequence option but left real-document behavior open.

## V1 · An editor can train, locate and record a judgment

Implemented reusable trained models, Viterbi segmentation, per-author bpc scores, immutable model predictions with a revision history, reload/export and a scored public-domain document split. verify.sh rebuilt evidence and checked exhaustive small-path optimality, uncertainty, held-out overlap and invalid inputs. The deliberately fixed parameters missed 2/2 block boundaries despite 13/16 correct labels. A review needs to distinguish which positions deserve close reading. Public corpus excerpts and artificial ordering are identified separately in the README.

## V2 · Preserve all held-out samples and reserve the unresolved mark

Reviewer /root/p13 demonstrated that an author literally named '?' collided with the editorial unresolved marker. The paired evaluator silently truncated extra documents, unknown authors and unmatched paragraph counts. Training now rejects the reserved name. Paired evaluation validates exactly two matching author sets, equal numbers of held essays, and nonempty equal paragraph counts in each constructed pair. These rules apply to this specific paired evaluation; inference supports more than two authors and arbitrary manuscript lengths. Added regression cases, reproduced and retained the original raw scores; verify.sh passed. One material gap remained: the reviewer could see local bpc scores, but could not prioritize paragraphs whose attribution would change under a nearly tied sequence.

## V3 · Surface the closest competing manuscript-level interpretation

Added exact max-marginal gaps and alternative authors to new cases. A forward and reverse dynamic program computes how much score the best competing label at each position costs, while allowing other labels to change too. show --priority orders the scarce close-reading time. In the public sample the new order is 4,2,3,1; the range is 9.546–56.759 nats. Compared with V2, which exposed only independent per-paragraph scores, adjacency preferences are now represented in the review priority. Unchanged PDF-free CLI and TSV workflow. Brute-force enumeration tests independent alternative paths, ties, and switch-cost extremes; verify.sh also checks a two-step unresolved→resolved edit after reopening. Historic evidence remains unchanged. This ranking is a model sensitivity measure; limited authors and good attribution with poor boundary localization remain the chief limits. See evidence/queue.txt and reviews/.

P13 在最终复验进一步检查旧模型。载入时也拒绝与人工待定标记冲突的旧作者名，并提示重训；优先队列对已修改段落同时显示模型初判与编辑决定，使竞争候选和分差的参照清晰。verify.sh 重新打开旧模型和已修改案卷检查两条路径。
