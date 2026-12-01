# Development evidence

| Stage | Goal and actual change | Executed verification | Remaining question |
|---|---|---|---|
| V0 | Implement consecutive risk-set updates including tied failures and right-censors, separate tail support for both estimands, and seeded generator. | Six unit checks and the five-machine hand fixture passed. Disjoint pilot seed 7007 gave counts still at risk at horizon 5 of 46, 144 and 14 for strong, weak and staggered. AJ estimates were 0.295736, 0.463666 and 0.280436. | Would sparse late follow-up allow every registered endpoint? |
| V1 | Generate and preserve every unit-level record, paired endpoints, all descriptive metrics, simultaneous intervals and a visual account of fleet dispersion. | Eight tests passed. 491,520 observed units, 6,144 paired endpoints, 12 scenario/horizon summaries, four registered decisions. Every endpoint had support. Hand fixture CLI and full study/figure commands in README. | Independent literature, implementation, and replication reviews; deepen the late-follow-up diagnosis. |

No experiment data were collected for the superseded HLL proposal. Competing Clocks began implementation after its common registration was confirmed.
