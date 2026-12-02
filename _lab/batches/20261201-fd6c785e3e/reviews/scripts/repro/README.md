# Independent reproduction probes

P05 authored these additional checks during review of P01–P04 on 2026-12-02, without editing the frozen subjects. Preserved output is from 05044ed6088875280851b77d40713e2e2d67d918.

Unpack the four project directories at a common root. Run `python -B challenge.py /path/to/archive/root` (Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 in the reviewed environment). The script checks finite-population corner bounds, small-n path risks with SciPy beta endpoints, count-ratio ties and real Lambert W roots, and normal-quantile quadrature of stereo depth coverage. The P03 tie is printed as an observation to allow comparing V1 with a repair; the expected mathematical classification is nonpositive. The README of each subject contains its full production reproduction command.

For the final V3 snapshot, run `python -B final_cases.py /path/to/archive/root`. The fresh test uses rational mixture corners, exact Markov-path masses, a separate stationary Poisson generator and SciPy normal-bin integration. Results from bad53ac421b3af539aa3300685bd66c77003a7b5 are in final-output.txt.
