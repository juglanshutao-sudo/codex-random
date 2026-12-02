# History Witness — design frozen before V0

Owner `/root/p12`; project `20261202-d5305138-P12`; 2026-12-02.
This is a standalone Python 3.12+ systems tool, not a claim of a new checking algorithm.

## Goal and complete workflow

A concurrency engineer records invocation/response events, chooses an executable sequential model, checks a bounded history, independently replays the resulting witness, or reduces a proven failure and reads its interval diagram. Deliver a strict JSONL reader, register/CAS, keyed registers with atomic multi-key operations, FIFO queue, set, extension API, exact three-way result, replay CLI, real threaded recorder, reducer, SVG export, runnable examples and verification evidence. No service or browser is required.

## Semantic decisions

- History format `history-witness/v1`: one `meta` record (model, initial state, clock), then invocation/response events. IDs and logical client names are nonempty strings; each logical client has one outstanding call. Recorded integer timestamps must be nondecreasing; file order resolves equal timestamps. Clock is `logical` or a shared `monotonic_ns`; merged unsynchronized machine clocks are unsupported. Event order defines the exact real-time relation.
- Responses are `ok` (known result), `fail` (explicitly guaranteed no effect), or `info` (unknown effect, e.g. timeout). No response is pending. A client with `info`/pending cannot issue another call: use a new logical client for a retry, retaining the unknown operation.
- `info` is not an object response; its operation stays open to history end. Search may append a successful response after the recorded history or delete an unresolved invocation. It must consider pending writes even when a completed read requires them. A failed CAS is an `ok` response with `false`, not a transport `fail`.
- Every completed `ok`/`fail` is mandatory. `fail` is a mandatory no-op with its recorded interval. At any search node, every available required or unresolved operation may take its model step. A goal contains all mandatory operations; unresolved operations not selected are deleted. This avoids an exponential explicit include/delete prepass while enumerating every relevant completion.
- A finite, pure model supplies initial state, validation and all possible `(next_state, result)` transitions. Built-ins are deterministic. JSON canonical state keys retain every semantic component and distinguish booleans/numbers. The extension API permits finite nondeterminism; models are trusted executable code.
- DFS explores orders respecting every response-before-invocation edge. Failed nodes are cached by `(selected operation bitset, full model state)`. No incomplete node is cached on budget interruption. Exhaustive failure is `nonlinearizable`; budget exit is always `unknown`; success has a complete standalone witness.
- Exact state, transition, time and input limits. The core checks a cooperative monotonic deadline, including preprocessing. CLI search is isolated in a child process to enforce a hard wall-time bound even for a blocked extension. Limits never produce a false success/failure.

## Partition proof obligation

Only built-in keyed registers may partition. An operation's footprint contains all keys it reads or writes; union-find joins keys touched by atomic `read_many`/`write_many`. Each resulting component owns a disjoint product-state factor. All transitions depend on and change only that factor; no operation straddles factors. The ordinary object-locality theorem then applies. Per-component witnesses are merged with global real-time edges and replayed against the full model. Queue and set remain whole objects; arbitrary extensions do not partition. A torn atomic snapshot must fail even when each individual key projection could pass.

## Failure reduction and evidence

Delete complete operation pairs (or unresolved invocation/info pair), retain surviving events verbatim and in order, keep initial state. Real-time edges among survivors are therefore preserved. Only accept a deletion after an exhaustive `nonlinearizable` check. Repeated one-operation deletion reaches a 1-minimal history only if every final deletion is proved linearizable; unknown tests make minimality `incomplete`. This is not a globally shortest counterexample. Reduction does not assert the small history was itself run against the system.

Witness v1 includes canonical history+digest, explicit sequential operation order, inferred pending results, dropped unresolved IDs, model identity and final state. Independent replay checks coverage, uniqueness, all real-time edges, each sequential transition and final state; built-ins use a separately written evaluator, not the search transition implementation. Plugins reuse their declared semantics, honestly limiting independence.

## V0 falsification probe (before implementation)

Core uncertainty: completion/deletion and global real-time constraints. Known-answer tests must reject a stale read and two successful competing CAS operations, accept a pending write observed by a completed read and an optional unused pending operation, respect equal-timestamp event order, and reject a torn two-key atomic read. First run must fail because the core does not yet exist; preserve that output. Budget: implement and run these exact cases before expanding the product. Stop/escalate if a sound finite enumerator cannot handle them; do not weaken semantics.

## V1 verification matrix frozen before primary runs

1. Independent permutations oracle on complete and pending histories up to eight operations, all four built-ins and equal timestamps; generated seeded cases plus known-answer traces. Compare unoptimized DFS, memo DFS and legal partition DFS on identical input; independently replay every successful witness.
2. Race traces: stale register read, double-success CAS, duplicate queue dequeue, impossible empty queue, lost set update, torn atomic read. Correct locked CAS and intentionally racy read/modify/write CAS must produce actual thread recordings.
3. CLI: malformed JSON, duplicate IDs/keys, missing response/result, invalid client reuse, unknown operation, state/step/time budgets, zero budget, output reopen, witness tamper, plugin import error, blocked plugin hard timeout.
4. Reducer: every retained event unchanged; original realtime edges preserved; exhaustive final single deletions; incomplete label under budget.
5. Performance: deterministic adversarial repeated-value history and independent-key history, state/transition counts and `tracemalloc` peak for pure DFS/memo/partition on identical model/history/budget. Report local results only, not speed claims against Porcupine or Knossos.

## Output design (codex-designer original method)

Four directions considered: (1) pale editorial evidence sheet with per-operation intervals and a numbered witness rail; (2) dark instrument console with dense swimlanes; (3) graph of precedence edges with radial state nodes; (4) ledger table with mini sparklines. Choose (1): the diagram must make overlap, pending intervals and inferred order immediately legible, while a ledger keeps full labels outside short intervals. Graph edges are optional and only for the chosen witness; exhaustive proof is not represented as one misleading conflict edge.

System: off-white background, near-black typography, teal valid witness, rust exhausted failure, amber unknown; mono labels, no decorative gradients, 8/16/24 spacing. SVG uses viewBox, accessible title/description, original operation labels with XML escaping, labeled pending arrows, ordinal witness badges, and a full-width text ledger. PNG previews are rendered output, never browser screenshots. Browser absent; inspect actual SVG-to-PNG rasterization locally.

V2 remains pending independent review. Candidate V3: sound temporal cut decomposition or stronger persistent search diagnostics, chosen only after evidence exposes a worthwhile gap.
