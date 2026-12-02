# Independent problem and literature review

Reviewer /root/playlist, 2026-12-01. I did not implement this project. Source revision 84a4301acddc0947dd3a1739c2acee1bf60b68c9, edge-echo--4e0021--p03. I extracted its tree using `git archive '84a4301acddc0947dd3a1739c2acee1bf60b68c9:edge-echo--4e0021--p03'` under /tmp/playlist-review-z2/edge-echo--4e0021--p03. Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0.

## External and analytical checks

Gustafsson’s original objective concerns agreement upon reversing the pass order. It supplies no optimum for error against arbitrary unseen continuations. The four choices and default endpoint extension length in the study agree with SciPy’s public interface. The endpoint study indexed under PMID 8945665 addresses smoothing/differentiation of real kinematic data and reports sensitive acceleration estimates near the edge. It establishes the motivation. The fixed synthetic continuations in Edge Echo allow assessment of filtered amplitudes under a different question. [Gustafsson manuscript](https://www.diva-portal.org/smash/get/diva2%3A315708/FULLTEXT02#page=1) · [SciPy 1.17.0](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.filtfilt.html) · [Kinematic endpoint study](https://pubmed.ncbi.nlm.nih.gov/8945665/)

The twin argument follows from the triangle inequality, with sharpness at the midpoint of the two outputs. For these linear filters, changing the phase of the common crop cancels in the difference response to the two unseen histories. The authors correctly give 18 distinct length/filter combinations and restrict conclusions to the panel. A generalized positive lower bound requires specifying allowed continuations and their amplitude.

```sh
python edge_echo.py twins
python edge_echo.py inspect --length 64 --phase 0.25 --order 2 --cutoff 0.15 --history mirror
```

At index 31 the computed references were −0.3286331959684452 and −1.3022292017184318. Using Python arithmetic on the last row of evidence/twin-demo.csv gave midpoint −0.8154311988434385 and worst error 0.4867980028749933. In the reflected case the maximum endpoint errors were 0.4569616149 (odd), 0.0091390332 (even), 0.2275753513 (constant), and 0.0374538040 (Gustafsson). Minimum symmetric trims were 11, 0, 10, and 7, agreeing with the quickstart discussion.

## Required precision correction

The opening Chinese paragraph says every shared estimator errs by at least 0.487. The midpoint example above attains 0.4867980028749933, strictly less than the printed threshold. Change the bound to at least 0.4867, or qualify 0.487 as approximate. This affects the literal mathematical statement under the main title. The 0.20 preregistered threshold and the actual numerical evidence are unaffected. Disposition: the problem framing and the bound derivation are sound. Correct the headline and check any repeated annotations for upward-rounded guarantees. I did not independently inspect all 1,080 rows.
