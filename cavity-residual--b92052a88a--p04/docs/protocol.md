# Protocol recorded before the V0 probe

We test steady diffuse radiosity in closed, equal-area exchange networks. Each submitted matrix F must be nonnegative, symmetric and row-stochastic, 0 ≤ ρᵢ < 1, and Eᵢ ≥ 0. Let J = E + diag(ρ)FJ. Each run initializes all patches at zero. Compare float64 ordinary fixed-point iteration and limited-memory Anderson mixing of fixed-point images (memory 4), using the same oracle for reporting and the same transfer-matrix product budget. Use absolute infinity norms in the emission units. The known solution of a uniform enclosure and dense pivoted direct solve serve as independent references.

## Falsifiable predictions

1. Under uniform E = 1 and ρ = 0.999, the true error is 1000 times the residual at the start to within 0.01%. At ρ = 0 it is one times the residual. Failure contradicts the predicted scale separation.
2. At least one heterogeneous high-reflectance enclosure will hit absolute true error 10⁻⁵ with fewer products using mixing than ordinary iteration. Failure within 80 products for both methods is censored and never called a tie in speed. For a second comparison evaluate true error at exactly the same budget (80). Record missed hits as null.
3. Negative control: with zero reflectance mixing cannot save a transfer product; both methods should first certify the exact solution on the second evaluation. Every measured error must obey residual/(1−max ρ) up to a documented roundoff allowance.

## Conditions and diagnostics

Study both strong and weak exchange in a two-region network, uniform and nonuniform reflectance, a localized one-patch source and a uniformly emitting case. The exchange graph is a geometry proxy. Model inputs are specified explicitly alongside output. Capture starting state and each evaluated state, method, charged products, residual, true error, contraction bound, energy imbalance, minimum J, and mixing rank/fallback. Use independent matrix construction and analytic checks for uniform controls. Products used by diagnostics must not give either method an extra uncharged fixed-point image. Record direct reference and numerical limitations.

The budget measures expensive transfer operations. Least-squares solves and direct reference construction incur separate cost. Speedups in products alone do not establish wall-clock speedups. Experiments are deterministic and do not support population-level or physical measurement claims.
