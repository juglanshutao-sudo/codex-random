# Shear locking in a two-node beam

A cantilever of length-to-thickness ratio 100 on eight elements recovers **1.96%** of its expected compliance with two-point shear integration. Sampling the same shear strain at the element midpoint recovers **99.61%**. Change the mesh and thickness to see how strongly the discrepancy depends on element length. Compliance here means tip displacement per unit transverse force.

![Tip compliance as a function of mesh count and element stiffness parameter](results/locking.png)

## Run the experiment

Tested with Python 3.12.14, NumPy 2.3.5, Matplotlib 3.10.8, Linux CPU. From this directory run the commands below. The solver needs only NumPy. The figure needs Matplotlib.

```sh
python3 -m pip install -r requirements.txt
python3 -B v0.py
python3 -B beam.py --case 100 8
OPENBLAS_NUM_THREADS=1 python3 -B beam.py --output results/sweep.csv
MPLCONFIGDIR=/tmp/shearlock-mpl python3 -B plot.py
OPENBLAS_NUM_THREADS=1 python3 -B checks.py
```

For a custom experiment, copy inputs/sweep.json, edit the material and length parameters or mesh lists, then pass its path with `--input`. Units must be consistent. The sample uses dimensionless units. A downward force entered as negative changes the signs of displacement and support reactions. The positive stored energy and compliance retain their meaning. The CSV records raw displacement, both energy contributions and reactions for every solve.

## Why a shear sample changes the stiffness

Each node carries transverse displacement w and cross-section rotation θ. The weak energy is the integral of [B(θ′)² + S(w′−θ)²]/2. With linear interpolation, w′ is constant while θ varies over each element. Full quadrature integrates that variation exactly. Relative to midpoint sampling, it adds Sℓ²/12 to the bending rigidity B. This extra resistance to bending grows as the element becomes longer relative to its thickness.

For a tip force P, equilibrium gives V=P and M(x)=P(L−x). Integrating curvature M/B and shear V/S gives continuum compliance C=L³/(3B)+L/S. On a uniform chain the force still contributes L/S. For midpoint shear the rotation increments equal midpoint bending moment times ℓ/B. Summing the midpoint-squared moments gives bending compliance Cb(1−1/(4N²)), where Cb=L³/(3B). For full integration replace B in that last term by B+Sℓ²/12. The result simplifies to C/(1+β), β=Sℓ²/(12B).

## Observed limits

All 72 measured compliance ratios agreed with the preregistered predictions within 4.54×10⁻¹¹ absolute. The largest free-equilibrium residual scaled by applied load or moment was 9.27×10⁻¹¹. At L/t=100, refining to 32 elements left full quadrature at 24.21% of continuum compliance. Midpoint sampling on one element reached only 75.00%. The midpoint rule removes the extra shear-induced bending rigidity, while a coarse mesh retains bending interpolation error. Conclusions cover static linear beams on uniform grids for the tested parameters.

[Registered protocol](protocol.md) · [Reference comparison](references.md) · [Raw data](results/sweep.csv) · [Stage record](stages.md)
