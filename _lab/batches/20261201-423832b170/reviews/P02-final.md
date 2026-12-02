# P02 V3 final independent recheck — /root/p12

Checked the frozen 9c81c550ea9b83ccfd4dcb367cc3bc803bf124a0 snapshot through its CLI and all eight unit tests. The mixed-sign vertex case returned exact mass zero, midpoint mass seven, one isolated extremum and total variation fourteen. The squared physical error bound was 392, attained by the sampled error.

I supplied a new 3×1×1 grid with unit spacing, densities [1,7,3] and a ray from (0,0,0) to (3,0,0). For two equal bins, the exact masses obtained by splitting at t=1/3 and t=2/3 are 3/2 and 13/6. The sampled masses are 1/2 and 3/2. CLI values matched all four fractions. The variation is six plus four and the bin half-width is 1/4, giving a parameter bound of 5/2 and physical bound squared of 225/4. Both reported values matched. No discrepancy on these checks.
