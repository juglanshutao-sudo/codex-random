# Development record

**V0 — Does the growth race produce informed choices?** Implemented cost-before-feeding turns, deterministic priority, breadth-first search and bounded seed rejection. Ran probe.py on seeds 0–4 at each of three tiers. All 15 routes replayed to victory; all ten tier 2/3 boards offered a legal losing opening. See evidence/core.jsonl. Search is deliberately restricted to small paper patches.

**V1 — Complete paper-to-checker flow.** Added three-tier campaign generation, six authored seed selections, separate spoiler book, coordinate replay and loss handling, A4 sheets with per-turn ledger. Implemented set-based exhaustive reference search independent of the bitset transition code. ./verify.sh regenerates the issued dataset, checks oracle lengths and executes fresh-board print, solve and replay. See evidence/verification.txt.

Four print directions examined against codex-designer wish-native SKILL and design-methodology: botanical ink illustration with leader lines, hexagonal specimen dish, folded ticket with compact repeated grids, or monochrome field ledger. Selected the ledger to support erasing, hand calculation and repeated annotations with a pencil. Rendered First flush via pdftoppm and opened the actual evidence/first-flush.png. Grid coordinates, claim ranks, terrain, rules and ledger were visible on one page. Physical printer output and human difficulty remain unmeasured.

V2 independent review pending at author freeze. V3 improvements will use review and reference gaps.
