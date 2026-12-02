# Follow-up protocol · exact CDF jumps

Written after the primary experiment was complete and before executing these follow-up conditions. This follow-up tests the assumption that increasing B recovers the ideal rule under every discrete quantile convention.

Use n=2, p=1/4 and 3/4, B=19,199,1999 and 96 replicates with the same master seed. At confidence .5 the mixed sample's conditional CDF is (1/4,3/4,1), hitting both target ranks exactly. The inverse-CDF ideal interval is [0,.5]. Prediction: at p=.25 analytic finite-B coverage for B=1999 is within .01 of .1875 and differs from ideal coverage by at least .15. At p=.75 ideal coverage is zero and finite-B coverage is within .01 of .1875. Reject each prediction if any of its inequalities fails.

Control: at confidence .6 the targets are .2 and .8, strictly inside the two surrounding CDF steps. At both p values we predict a B=1999 coverage within .002 of the ideal .375. Repeat-count Monte Carlo estimates are descriptive diagnostics, with decisions based solely on the analytic finite-B distribution. Save both sets of raw exports.
