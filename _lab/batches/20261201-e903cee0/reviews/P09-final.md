# Lumen Rake · independent final review

Reviewer /root/p14, independently of implementation. Extracted the project blobs at `65137352f5b230c072622f7de6c7207a1030638a` into a private directory. `python -B -m unittest discover -s tests -q` passed all 11 cases. Rebuilt the Type C quarter-web fixture from [the initial review](P09-independent.md) and exercised the public CLI.

| Input and invocation | Observed outcome |
| --- | --- |
| 2019, horizontal 0/30/90°, alternating 10/40/10 cd planes and multiplier 2, --format json | Both poles had measured scaled extrema 20/80 cd and separate inconsistency warnings. A constant-valued variant generated zero pole warnings. |
| Same file with 0/90/183° | Exit 2 and message naming the 177° missing seam. Explicit --assume-periodic succeeded with measured span 183°, inferred span 177° and model periodic_interpolation. |
| 0/180/360°, same intensities | Complete web recorded span 360°, no inferred seam and model full. The 2002 edition of the 183° input retained compatibility while explicitly recording the inferred 177°. |
| 40 cd isotropic distribution; --cones 0.01,37,50,99.99 | Compared all returned half-angles with acos(1−2p/100). Maximum discrepancy 8.53e−14°. Replacing all readings with zero yielded total 0 and four null cone angles. |

Using the published 73-by-5 Ledalite input, independently checked SHA-256 2c3673448da8257edebeaf72ca6547e684ac7129ec2b0135e01c6347ec7b7205. Ran `python checks/compare_measured.py examp1.ies` and `python lumen_rake.py examp1.ies --zones 0,90,180 --cones 10,50,90 --format json`. Total reported flux was 5296.65492417 lm. Separately parsed the input numeric grid, trapezoid-averaged its horizontal quarter, integrated sin-weighted vertical intensity at 180,000 interval midpoints and inverted the accumulated array by linear interpolation between adjoining bins. This independent total was 5296.65492436 lm. The three reference angles were 25.92930205°, 115.85865710° and 153.65929773°. All three CLI angles were within 3.3e−9°. The check validates integration of the published data.

Signed /root/p14. The original coverage and pole-diagnosis defects are resolved, and the inverse-flux extension passed the measured-data, analytic and dark-fixture checks.
