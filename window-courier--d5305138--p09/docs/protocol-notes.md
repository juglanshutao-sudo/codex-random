# Protocol contract and bounded safety reasoning — recovered 1.0.1

This argument applies to the stated simulated model, not arbitrary networks or
TCP. A finite matrix checks the implementation; it does not prove all schedules.

## Actor knowledge

Sender owns source bytes, local source cursor, pending entries and timer
generations. Wire encodes only kind, finite epoch, finite seq, payload and CRC.
Receiver.receive(raw) has no expected source/length/hash, no sender index and
no channel tx ID. Channel rules observe only wire identity and send occurrence.
Oracle sees the original bytes only after the state machines have run.

## Preconditions

1. Fresh isolated session, empty channel, same endpoint configuration/frontier.
2. Each (epoch,seq) refers to one immutable DATA or FIN within the finite session.
   Retransmissions retain bytes; capacity includes FIN and is prechecked.
3. Channel loses/delays/duplicates packets or flips one bit without recomputing
   CRC. It cannot forge a different CRC-valid packet in this model. CRC32 is
   not authentication or a promise against adversarial/multiple-bit corruption.
4. W<=M/2. Epoch membership uses visible epoch and seq differences, never a
   guessed generation recovered from observer metadata.
5. Same-tick arrivals precede expiration and timeout; obsolete local timer
   generations have no effect. Remaining ties are insertion-ordered.

## Safety argument

Induct on the receiver frontier. A valid current identity has one immutable
source payload by conditions 2–3. The buffer accepts it once, DATA is appended
only at the frontier, and then the frontier advances. An old epoch cannot become
a newly used identity because epochs never repeat. A recent old identity may
cause an ACK but cannot append data. FIN closes only after all preceding
identities have delivered. The one-past-final local frontier is never sent.

At Sender an ACK clears only an outstanding equal visible identity; in this
model it came from the receiver seeing that frame. Window base advances through
a contiguous acknowledged prefix. Receiver FIN and sender completion can thus
occur at different times. The closed receiver re-ACKs the previous window, so
a lost final ACK does not prevent eventual successful completion.

The finite epoch field openly enlarges the identity namespace. This is not an
unbounded reliability solution using only seq_bits bits. Once capacity would
be exhausted, no transmission begins; restart/cross-session old packets are
outside the fresh-session assumption.

## Lifetime, liveness and stopping

Every copy has a birth time. Delay==L arrives; delay>L expires at L. ACK is a
new packet with its own lifetime. Explicit non-reused epochs remain distinct
even when L is large; merely imposing some L does not justify fast seq reuse.

Per-frame timers keep retrying until acknowledgment. Liveness requires eventual
successful necessary DATA and ACK delivery, within finite experiment budgets.
Permanent loss is not guaranteed to terminate successfully. max_time/max_events
stop with partial output and recorded decisions, and independent oracle rejects
the incomplete result. They are processing/time bounds, not a hard memory cap.

After protocol completion, the runner drains retained network copies. Stale
timers can outlive all packets; quiescence_tick therefore records last channel
activity, while last_tick records simulator end. Late copies are not silently
deleted when the sender decides it is complete.

## Executable counterexamples

wrap-alias.json holds the initial DATA seq0 until the receiver again expects
seq0, while delaying the genuine next generation. The modulo-only receiver
appends byte0 instead of byte4 although M=4, W=2 and L=100 all hold. Explicit
epoch rejects that old DATA. ack-alias.json retains an initial ACK until the
same sequence is outstanding again and loses the genuine next-cycle DATA. The
unsafe sender can falsely acknowledge another generation; independent original
bytes and closure checks expose the failure. Both cases are saved and replayed.
