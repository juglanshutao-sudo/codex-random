# V3 frozen transport comparison protocol

Status at freezing: V2's 12 tests passed; V2 full-resolution 576→864 replay is still running. No V3 production trajectory or image has been run. This is an authored-art material investigation, not a claim of inventing a numerical method. The original V1 72-second movie, prints, recipe and checkpoints remain historical bytes.

## Question and outcome policy

Does a truly conservative, bounded finite-volume dye transport retain pigment mass and fine material structure better than bounded MacCormack under the same evolved flow? Conservation is a numerical hypothesis; visual preference is open. Keep negative outcomes and actual costs. If the new method is duller or more diffuse, retain the V1 artistic edition and present V3 as a comparison capability, rather than declaring conservation an aesthetic win.

## Fixed primary comparison

- Use the exact frozen `recipes/tidal-seam.json` (SHA-256 of canonical score `646f14665930cdb224d65ccdf6a6b71748a0d059d756c23f979de12117438959`), seed 1139, 1728 frames / 72 seconds / 24 fps.
- Velocity grid 320×180; dye grid 960×540; two scalar channels. Advance velocity/pressure once, share exactly the same projected face arrays, geometry, substep timestamps, and source arrays with both methods. Independently compare u/v/p at the six V1 checkpoint boundaries to the original arrays.
- Both comparison dyes use float64. V1 remains float32. Both comparison methods use the same piecewise normal-linear, tangential-constant (RT0) reconstruction of the MAC velocity. This field preserves each coarse cell's divergence on every fine cell and has zero wall/obstacle flux. V1's tangential bilinear interpolation is not used in this controlled pair. This is disclosed rather than conflated with a byte-identical V1 dye replay.
- Control: the existing RK2 backtrace / bounded MacCormack scalar algorithm, on that common reconstructed field. Treatment: upwind donor-cell flux plus MC-slope MUSCL flux correction with multidimensional Zalesak-style cell gain/loss budgets, integrated as two convex Euler stages (SSP RK2).
- Model timestep per displayed frame is 0.38/24; existing flow CFL and viscosity subdivision is unchanged. The dye flux method may subcycle within each held flow substep so the largest sum of outgoing face Courant numbers is ≤0.8. Sources and decay are applied once at the common flow-substep time, never separately for additional FCT subcycles.
- No per-step mass renormalization, no transport clipping, no recolouring, and no altered event timing. Both use the same material transform. [0,4] saturation remains only in the declared source/decay operator and is accounted as a sink.

## Conservative update and geometry

The cell-average update is q_new = q_old − dt/h_d · (F_right−F_left+G_bottom−G_top). Each internal face owns one flux used with opposite signs by its two cells. Outer and solid faces have exactly zero flux. Thus total cell mass changes only by boundary flux, floating-point roundoff, explicitly recorded source/sink or geometry removal. Mask opening adds empty cells; mask closing, if an edited score does it, has its removed scalar mass recorded as a separate sink.

The low-order donor update is positive under the outgoing-sum CFL restriction. The high-order candidate uses MC-limited piecewise-linear states. Cellwise sums of all proposed antidiffusive gains/losses are restricted against neighbourhood bounds of the old and low-order states. Each face takes the stricter donor/receiver allowance. SSP RK2 averages the original state and a second bounded Euler step. This is a documented combination of established techniques, not a verbatim implementation or a claim of global multidimensional TVD.

For fine indices inside coarse cell (i,j), U(x,y) interpolates u[j,i]→u[j,i+1] only in x, and V(x,y) interpolates v[j,i]→v[j+1,i] only in y. Their fine-cell divergence is exactly the coarse difference quotient up to roundoff. Tangential discontinuities across coarse edges are a real reconstruction limitation. Both methods see the same field; scalar subcycling is a property and cost of the treatment.

## Independent mass accounting

Measure channel mass as a float64 sum of cell averages times h_d², independently of returned transport diagnostics. Record before/after advection and before/after each common source/decay/saturation operation. Maintain an expected mass by recurrence from the original zero state, deposited mass, scalar decay and recorded geometry/saturation sinks. Do not overwrite this expected mass with measured mass after any step. Report signed and absolute residual relative to total deposited mass, the maximum residual over time, and raw per-frame rows. Use periodic long-double sums as a crosscheck, not as a mass correction. Record transported mass defect separately so prescribed decay cannot be mistaken for numerical loss.

## Frozen semantic tests and manufactured check

Before transport implementation, run a test that requires the new transport module and preserve its actual import failure. Tests then cover: zero-flow identity; random projected incompressible face field with a baffle (mass/positivity/closed-face transport); uniform scalar under fine divergence-free reconstruction; excessive CFL handling by actual subcycling; and exact checkpoint continuation for the new method. No tests merely repeat the implementation's flux formula as their oracle.

A compact smooth packet translated at constant speed, away from walls and the gate, supplies an independent analytic solution. Compare both methods on two resolutions with identical float64 field, dt and input. Report L1 error against the translated analytic cell sample, peak/variance broadening, mass change, extrema and cost. This is a discretization diagnostic, not the main artwork or a substitute for the full trajectory.

## Primary thresholds and visual evidence

- All states finite; zero solid-face velocities; zero solid dye; dye ≥−1e−12; transport-only maximum does not exceed its previous global maximum by more than 1e−10 in closed divergence-free tests.
- Conservative transport relative mass defect <1e−10 in semantic tests and cumulative source/decay-corrected residual / deposited mass <1e−9 in the primary run. Record actual numbers and fail visibly if exceeded. MacCormack has no prespecified conservation pass criterion: report its measured error honestly.
- Compare channel peaks, concentration-gradient variation/energy normalized by mass, high-threshold area and mass-normalized second moments at 20/42/63/72 s. These describe material structure, not an objective beauty score or guaranteed filament fidelity.
- Export a complete 72-second side-by-side comparison and complete treatment film, matched 20/42/63-second print images and encoded-frame contact sheets. Inspect the actual decoded cross-chapter frames and prints after ffprobe counting and full FFmpeg decoding. Do not claim playback if none occurred.
- Save each pair of exact states and its cumulative ledger at six durable 12-second boundaries. Resume from the last verified pair. Include a public CLI and an editable study JSON; record errors and a real saved/reopened continuation.

## Primary sources actually read for this stage

1. Steven T. Zalesak, *Fully Multidimensional Flux-Corrected Transport Algorithms for Fluids*, JCP 31 (1979), 335–362. Read the original paper PDF, introduction/flux form, §§II–IV, and the donor/receiver gain/loss limiter equations. The important constraint is joint accounting of all faces in a cell. We use its general limiting principle with our stated donor/MUSCL candidates, not copied code. https://data.coaps.fsu.edu/pub/eric/OCP5930/Papers/FCT-JCPv31.pdf
2. Sigal Gottlieb and Chi-Wang Shu, *Total Variation Diminishing Runge-Kutta Schemes*, Mathematics of Computation 67 (1998), 73–85. Read introduction and convex-Euler decomposition/CFL argument. This motivates two bounded Euler stages; it does not prove our full spatial operator accurate or our artwork superior. https://www.cfm.brown.edu/people/sg/SSP1.pdf
3. Kyle Mandli / Randy LeVeque, official Clawpack limiter documentation. Read the limiter interface and MC/minmod catalogue as terminology and implementation context; no Clawpack dependency or copied source. https://www.clawpack.org/pyclaw/evolve/limiters.html

Copyright remains with the cited authors/publishers. Only bibliographic links and this reading record are included, not copies of papers or their figures.
