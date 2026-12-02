# Particle Order · experiment charter

A sequential Monte Carlo analyst can replay a controlled permutation of the same probability measure, observe its sampling error, and ask if that mechanism explains error over a room-temperature trajectory. The ambitious target is an analytic calibration plus a paired, fully simulated longitudinal comparison with an independent Kalman reference. A negative or uncertain result on the sequential hypothesis is a deliverable.

V0 targets the difficult ordering mechanism. Enumerate the two offset phases of the alternating 19 °C / 23 °C cloud, inspect individual ancestor selections, and require the sorted version to conserve the 22 °C mean. V1 implements all cells defined in the frozen preregistration, saves the inputs, every fixed-cloud outcome, trajectory estimates, metrics and uncertainty, and includes a numerical replay check. Review should test inverse-CDF endpoint semantics, common random streams, gap handling and the inference unit.
