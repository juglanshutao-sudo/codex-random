# Sources and comparisons

Inspected on 2026-12-01. The cited works informed the benchmarks. All implementation, simulated samples and plots in this directory were generated for Array Bearings. No source code, diagrams, recordings or datasets from these works were redistributed. License information for external dependencies is available with those distributions. This project directory does not add separate license terms.

| Inspected work | Specific comparison and retained difference |
| --- | --- |
| [ARLpy beamforming and array processing](https://arlpy.readthedocs.io/en/latest/bf.html) | Inspected its plane-wave steering, time-domain delay-and-sum and broadband functions. The lab benchmarks coherent summation with fractional delays and total power. ARLpy also offers windowed broadband analysis and adaptive methods. Our short periodic trial uses one DFT and a closed-form comparison. |
| [Pyroomacoustics direction-of-arrival base class](https://pyroomacoustics.readthedocs.io/en/pypi-release/pyroomacoustics.doa.doa.html) | Inspected its microphone positions, far/near modes, 2-D circular scan, frequency-domain snapshots and reference-azimuth plotting. We retain explicit coordinates, full-circle scanning and a truth overlay. The toolkit supports multiple sources, time snapshots and 3-D geometry. |
| [PySDR, Beamforming & DOA](https://pysdr.org/content/doa) | Inspected its array beamwidth, half-wavelength spacing and grating-lobe demonstrations. Our broadband/single-tone pair tests mirror symmetry and confidently wrong maxima in a synthetic acoustic line array. The chapter uses RF examples and covers adaptive estimators beyond this lab. |

The 2-D coordinate convention here measures angles from the positive x axis. This places 0° at endfire for an array extending along x. Broadside conventions in other examples may use a different zero.
