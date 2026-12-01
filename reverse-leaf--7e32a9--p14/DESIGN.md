# Reverse Leaf design

An instructional interactive stack machine that permits exact reverse steps, future replay, and branching by supplying different input. Compare full state snapshots with per-instruction inverse records. Snapshots simplify access but copy every cell. Compact inverse records keep the cells lost or replaced by each instruction plus its prior instruction pointer. For this linear history the inverse representation is preferred. Forward recovery re-executes instructions and checks saved state digests. Each command runs on a single machine and the history explicitly retains discarded futures as exportable logs.

V0 checks generated legal programs against an independent forward oracle and reverses every state. V1 adds signed arithmetic, conditional jumps, bounded histories, an interactive shell and portable checked logs. Plans and output are JSON for convenient independent checking.

## V2 and V3

Independent reviewer `/root/review_p14` found that V1 commit `a91004a9` silently treated a missing or null cursor as zero. The decoder now requires a presence-checked integer for both accepted log versions. Existing integer-cursor V1 logs remain readable and continue to save in V1. The original V1 CLI saved `examples/v1-session.json`; the updated executable read it and reported the original cursor, output and branch.

V3 commits stack and output independently with prefix hash chains. Every cell prefix has a 32-byte root. A drop or replacement preserves the unaffected prefix, and rewind reconstructs from that prefix and the inverse delta. The snapshot hash uses the chain tails, lengths, PC and halted bit, with a fixed binary encoding. New sessions use a version-2 digest, and version-1 import retains the legacy JSON digest. Active and archived branches are verified in the same version on reopen.

The growing-stack benchmark times 4096 successive pushes together with the whole recording path, excluding CLI rendering and file I/O. Three samples showed legacy 186–204 ms per run and incremental 2.28–2.81 ms per run on the task host. This demonstrates the behavior on a stack-growth workload. A real REPL emits the current stack and therefore still performs work proportional to its size when printing. Prefix roots add memory linear in live cell count, separate from inverse history. The tests include forward/backward digest equivalence, archived branch reconstruction and changed digests. Independent V2/V3 retest is pending.
