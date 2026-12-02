# Timing experiment protocol

Before implementing a network, test a 3 ns buffer with isolated positive input pulses of 2, 3 and 4 ns beginning at 10 ns. The inertial model should suppress only the 2 ns case. Transport should emit edges at 13 and 13 + width ns in every case. A mismatch, including suppressing a pulse exactly as long as the delay, fails V0.

For V1, compare every wire of deterministic generated acyclic networks with a separately written, integer-tick waveform model, and check hand calculations on a reconvergent network. Reordering input records or independent gates may not change any waveform. Check the exported waveform with an external implementation. Save commands, raw results and limits.
