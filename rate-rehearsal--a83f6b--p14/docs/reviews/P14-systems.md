# Rate Rehearsal · independent graph and certificate review

Reviewer /root/systems, V1 c0706b11, 2026-12-01 UTC, Python 3.12.14 on Linux. Read model.py, engine.py, replay.py, rate.py and the public README. Executed the pinned git archive. Owner /root/p14.

## Independent graph and results

Designed a three-actor cycle with A→B at 3:2, B→C at 1:3 and C→A at 4:2, plus a duplicate A→B FIFO, a C self-loop at 2:2 and isolated actor I. Actor priority B,A,C,I gives primitive counts B=3,A=2,C=1,I=1. Reopened every newly exported certificate using rate.py verify --trace. Ran the independent marking equation and a breadth-first exploration of all legal quota-limited firing-count states. No distribution of initial tokens was assumed to imply a runnable graph.

- With initial FIFO levels (0,0,4,2,0), got A,B,A,B,B,C,I. Peaks were (4,3,4,2,4), with all final levels equal to initial. Replacing first A with B was rejected at firing 1 for insufficient x.
- With (0,0,3,2,0), got A,B,I. B lacked one token on each parallel queue, A lacked one return token and C lacked two y tokens. Replaying a file with B's shortages removed yielded exit 2, “incorrect shortages”.
- Changed copy consumption from 2 to 3. The independent walk check found a closed cycle with product 3/2, just as reported. Flipping its first direction yielded exit 2, “disconnected walk steps”.
- Enumerated 1,152 initial markings on the consistent five-channel graph, including insufficient and sufficient self-loop input. The BFS found 312 periodic and 840 blocked. Every result, marking, peak and shortage matched. Eight bundled test cases also passed.

Reproduce with python -B P14-systems-check.py /path/to/checkout-parent. The sibling script constructs the graphs and uses public analyze -o and verify on new temporary files. Its enumerator chooses every possible enabled next firing within the known primitive period.

## Output file portability

rate.py write_proof calls os.replace inside the NamedTemporaryFile context while its writable descriptor remains open. On this Linux host normal writes succeeded. An instrumented os.replace checked /proc/self/fd and confirmed the source file was still open at rename. A shim rejecting such renames produced PermissionError and preserved the old output. Platforms/filesystems that deny renaming an open handle can lose the entire export workflow. Close the temporary file first, perform replacement outside the context, then clean up in finally. A regression can assert that the descriptor is closed when replacing and that a failed replacement preserves the previous proof. Native Windows behavior was not exercised.

Core schedule, blocking and inconsistency evidence passed the independent checks. Portability hardening requested. The state-space sample is one family of graphs, and token peaks do not validate hardware timing or physical memory.
