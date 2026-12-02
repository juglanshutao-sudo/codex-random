# P15 final independent release review

**Verdict — CHANGES REQUESTED.** Reviewer final_systems used a private git archive of batch 20261201-2cf221aeab at c9b541e4257aac7041b2ba5890fee4359c4b656b. I read the project agreement, DESIGN, README, STAGES, release_b’s V1 review, the game rules and phase/solver implementation. The new equilibrium solver matches independent solutions for an uncommitted round. A live correspondence save can return advice for bids the players have already committed.

## F1 — The analyze and equilibrium commands ignore pending correspondence orders

Owner is P15. In auction.py, run() receives both outstanding commitments and open bids from replay(), then sends the settled position alone to choices() or mixed_analysis(). The following case exercises the public interface.

1. Start a mail match with seed 25. Play seven rounds with the bid pairs (1,2), (1,1), (1,0), (1,3), (1,0), (1,0), (1,0). Round eight starts with wallets [2,3]. The equilibrium correctly reports −10/11 and probabilities 7/11 on A=0 and 4/11 on A=2.
2. Use seal and commit for A=2 and B=3 and open only A’s order. The public show command now reports opened ["A"]. The equilibrium command returns byte-equivalent JSON values to step 1, including 7/11 on A=0. The game correctly rejects a new A=0 order with “seat already committed.” The same unconditional set of actions is offered by analyze.
3. Open B’s order and ask for the final-round equilibrium. The value is −6. Completing this game at zero coin balances yielded A=12, B=18, matching −6. Once A=2 was public, its fixed row in the payoff matrix was [8,8,−6,−6]. The original randomized guarantee could no longer be obtained.

Acceptance requires both commands to give players a phase-accurate interpretation for a fresh round, after the first commitment, after both commitments and after a partial opening. One small correction is to accept both analyses only before any commitment, with an actionable error for in-progress mail rounds. Alternatively, expose the round-start analysis explicitly as counterfactual in the result and document that it ignores committed/revealed orders. Cover the partial-round CLI in regression checks and verify that the sample’s precommit equilibrium stays intact. This finding was first observed on the V3 reviewer run and remains open at this revision.

## Other verification

Using SciPy 1.17 HiGHS, I solved 250 independent seeded matrices (76241) with rectangular dimensions, signs, repeated rows/columns and one-action cases. Optima for both LPs agreed with the custom simplex value (tolerance 1e−8). Every reported probability and unilateral deviation also passed exact rational checks. I tested 40 live CLI saves from 20 seeds at rounds eight and nine, including full wallets and mixtures of low, zero and uneven balances. I rebuilt each payoff from public state using independently implemented scoring. Each round-eight entry used a full enumeration of actions and both saddle bounds on the final subgame, checking the last-round reduction. All payoff matrices, pure bounds, strategy certificates and LP values matched. The seed-25 sample reproduced evidence/equilibrium.json.

The shipped ./verify.sh returned zero including solo and mail campaigns, validation, paper order and protected replay. I separately played a seed-96 solo campaign over nine CLI calls, reopened it and matched its A win (16–14, wallets [1,0]). The seed-25 correspondence game above also reopened to its final nine-entry ledger. The OpenSpiel, boardgame.io and python-chess references describe the simultaneous-action, phase and replay precedents. V1's original good result and the numerical V3 findings stand within their respective scopes.
