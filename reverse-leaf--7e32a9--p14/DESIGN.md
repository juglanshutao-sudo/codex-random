# Reverse Leaf design

An instructional interactive stack machine that permits exact reverse steps, future replay, and branching by supplying different input. Compare full state snapshots with per-instruction inverse records. Snapshots simplify access but copy every cell. Compact inverse records keep the cells lost or replaced by each instruction plus its prior instruction pointer. For this linear history the inverse representation is preferred. Forward recovery re-executes instructions and checks saved state digests. Each command runs on a single machine and the history explicitly retains discarded futures as exportable logs.

V0 checks generated legal programs against an independent forward oracle and reverses every state. V1 adds signed arithmetic, conditional jumps, bounded histories, an interactive shell and portable checked logs. Plans and output are JSON for convenient independent checking.
