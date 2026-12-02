# Periapsis Bench · frozen study protocol

Declared before the first solver run. The problem is the two-body elliptic equation E − e sin E = M, on binary64 e ∈ [0,1), |M| ≤ π (stored binary64), with angles in radians and semimajor axis a=1. Inputs themselves define the problem. Each high-precision reference must import their exact binary values. Conclusions concern these finite cases and these implementations.

## Confirmatory grid

Let δ = 1−e = 2^−k with k ∈ {4,8,16,24,32,40,48,53}. For each, set M = q δ^(3/2) for q ∈ {0.01,0.1,1,10,100}. All 40 positive cases are included. No timing race or random sampling. Report signed-M and boundary controls separately. The scaling comes from balancing δE and eE³/6 when E is of order √δ.

* H1. On the 40 paired cases the median number of residual evaluations in cubic-seed guarded Newton is strictly smaller than that in M-seed guarded Newton. Count each tested iterate once and score failures as 65, after at most 64 evaluations. Compare medians across the same 40 cases; also publish individual paired counts. Both use the same residual, bracket, derivative, update acceptance and convergence rules. Initializer and projection cost are excluded, so iteration differences do not establish elapsed-time differences.
* H2. Among the same cases there exists at least one for which M-seed Newton using only a binary64 absolute residual threshold of 1e−14 returns a value whose independent high-precision absolute residual is ≤1e−14 rad but whose true-anomaly error exceeds 1e−6 rad. Failure to find such a row refutes the grid-specific existential prediction.
* Both claims are scored separately; a tie fails the strict inequality. Report any failures and cases where the cubic seed does worse. Bracket-only bisection is a control. Report absolute residual, |ΔE|, |wrapped Δν|, and Euclidean position error in units of a for each returned solution. Include the float-computed residual and an independently evaluated residual. Failure to return a solution is never silently removed.

## Controls and sensitivity

Include e=0,0.5,0.9 with mean anomalies 0, ±1e−8, ±0.1 and π. Test odd symmetry and near-π, tiny-M, and high-e boundaries; vary the loose residual decision among 1e−10, 1e−14 and 1e−18 on all 40 inputs. Study is about arithmetic in a fixed Kepler ellipse, without orbit propagation or observation error. Reader can rerun an individual case and the whole data sweep.
