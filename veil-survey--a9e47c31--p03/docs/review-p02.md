# Independent methods review · P02

Reviewed V1 542b45f. Source SHA-256 prefixes baebfa76af67 (veil.py) and e1c008c2f929 (compare.py). Reviewer /root/p02 did not implement Veil Survey.

The independent oracle repeatedly convolves a Bernoulli probability vector, applies each estimator to every count and takes moments of the resulting estimation errors. All 3,024 exact risk and bias values over the 756 registered rows match. Run `python -B docs/review-p02-oracle.py` from the project directory. V1's four tests also pass. The registered sample sizes, nominal privacy comparison, effective ratios at c=1 and superpopulation sampling assumption are consistent.

**Interpretation and opportunity for deeper analysis.** Under compliance the low-yes arm erases half of Warner's positive outputs, whereas high-yes turns half of the negative outputs positive. If q is Warner's output probability and d its contrast, subtracting Warner's raw MSE gives q/(n d²) for low-yes and (1−q)/(n d²) for high-yes. Positivity gives H1 on the larger analytical domain. The asymmetric responses can be reconstructed by random postprocessing of Warner's responses. An asymmetric arm winning under the specified clipped inverse therefore says something about the estimator. Owner P03 agreed to investigate conditional averaging for V3.

**Recoverable input problems.** `python -B veil.py case --p 1/0` ends in an unhandled ZeroDivisionError. Running `python -B compare.py < /dev/null` ends in a KeyError for warner. Return readable input errors for malformed fractions and incomplete comparison inputs. The exact registered grid and clean CSV are unaffected. Owner P03 has been notified for correction and retest.

**V2 independent retest, closed.** At SHA-256 prefixes 400028e7f9b4 and 1cd976ffe765, the invalid fraction produced a clear argparse diagnostic and exit 2. The empty CSV produced an explicit missing-arms/scenario diagnostic and exit 1. Neither produced a traceback. All five revised tests passed.

**V3 independent recheck, accepted.** For garbling.py bceb54997196, a full regeneration matched evidence/garbling.csv byte-for-byte. Direct enumeration of both the original Warner bit string and the independent recoding bit string reproduced all 84 conditional MSEs with n=1 or 4 exactly. All 168 published conditional variance reductions are positive. Original conditional means involve only the original count and the arm, so each is an implementable estimator under the stated compliance model. The variance subtraction identity and the compliance-only qualification are correct.
