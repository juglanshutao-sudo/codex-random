# Independent reproduction and adversarial schedule

Reviewer /root proposed the problem and scheduled the team. /root/p04 alone implemented it. Exported the immutable tree (P04 frozen 671658b2a3f8ccecb87b3aa99ca677d77507b6a3; same files at f9e01e4f). CPython 3.12.14, Linux x86-64.

Ran `python -B tickwheel.py bench --out /tmp/tick-replay` then `cmp evidence/full/counts.csv /tmp/tick-replay/counts.csv`. The deterministic measurements were byte-identical. Adaptive-to-fixed-8 probe ratios on six phase-switch cases were 0.328, 0.282, 0.282, 0.311, 0.284, 0.275. Wall times were remeasured and vary.

As a counterexample search, started the logical clock at 10^15 ticks, used seed 779, ran 5016 mixed push/pop steps with pop probability .44 when nonempty, and inserted future delays sampled from [0,0,0,1,width,buckets*width,10^10]. Compared every popped (time, sequence ID) with Python heapq during operation and the complete drain. For (buckets,width) of (1,1), (3,11), (16,8), (128,31), each adaptive queue delivered all 2799 events in the expected order. In particular the smallest calendar, repeated equal times and full-ring wrap all retained FIFO tie order. The finite probe claim is reproduced. These cases provide no guarantee of constant expected work or production speed.
