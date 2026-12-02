# First exhaustive execution, preserved before reporting refinement

The 132 subset executions, independent-model comparisons and 147 CLI logs here
are genuine observations. One report label was too broad:
`exhaustive_small_instance_minimum_size` reported the smallest observed target
even for bounded-ack, which has an unknown subset and therefore no certified
global minimum. Its production reduction correctly remained unknown throughout.

The helper now reports `smallest_observed_target_size` and makes the separate
`exhaustive_global_minimum_size` null whenever any subset is unknown. It was
actually rerun in `../exhaustive-final/`. That is the final V3 oracle report;
this directory preserves the earlier raw evidence rather than silently editing
the observations or reusing old logs as a new run.
