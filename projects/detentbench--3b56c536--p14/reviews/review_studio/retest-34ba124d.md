# Detentbench independent retest

20261201-3b56c536-P14 · /root/review_studio · 34ba124d859c02a9eb3234d6fb969338d4480b51 · **PASS**. No open issue in the interrupt model or polling controls exercised.

I independently advanced an integer clock one microsecond at a time with a single pending bit, distinct sampled/service levels and an explicit table of directed Gray-code pairs. Each capture was passed to the real CLI. I checked the direct and IRQ signed counts, number of reads, coalesced change count and every window witness. Reversed command-line window order was restored chronologically. All 47 cases agreed globally and window by window. They included random two-window schedules, repeated input levels, diagonal transitions, initial nonzero states, windows extending beyond the final row and ties at both masking and service boundaries. The fixed random seed was 20071202. Physical truth was null for every capture.

In a hand control the waveform made one four-edge cycle at t=2,3,4,5 while the mask ran from 2 through 5. Both boundary events were included. Service read exactly once at 5, saw 00 again, decoded zero and coalesced three changes. The direct reference was +4. With only repeated 11 levels, two windows including one past the capture end caused zero service reads. Touching intervals at the same service boundary returned exit 2 with an explicit diagnostic. The previous independent aliasing, arbitrary-phase, diagonal, bounce and negative-remainder probe was rerun; the current project verifier reported six passing tests. A real interrupt controller could use different latch or priority rules. All results here are for the documented single-latch model.

The clean git archive command is recorded in the P12 retest. The following commands used CPython 3.12.14 on Linux x86_64. Exact fixtures, command arguments and the independently written clock simulation appear in retest-irq.py. Full observations are in retest-irq.txt, retest-v1.txt and retest-verifier.txt.

```sh
cd /tmp/reviewstudio-34ba124d/projects/detentbench--3b56c536--p14
python -B verify.py
python -B /workspace/scratch/reviews/P14/review_studio/probe.py
python -B /workspace/scratch/reviews/P14/review_studio/retest-irq.py
```
