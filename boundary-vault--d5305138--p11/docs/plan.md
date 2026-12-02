# Boundary Vault implementation plan

Goal: complete local immutable directory snapshots and controlled verified restore.
Architecture/spec: [design.md](design.md). Python standard library + C++20, Linux.
Git operations and independent-review assignment belong to the root agent.

Using writing-plans and test-driven-development for specific semantic risks;
autonomous execution is explicitly authorized, so no ordinary approval gate.

1. Freeze tests and mathematical oracle, run the missing-implementation red
   probes. Implement C++ frames and prove buffer invariance and known answers.
2. Implement descriptor-anchored immutable objects, fsync publication, strict
   schemas and capture. Reopen a snapshot, verify and restore it byte-for-byte.
3. Complete CLI diff/list/inspect and failure reporting. Exercise genuine disk
   corruption, unsafe source types, path injection and interrupted publication.
4. Build source/wheel packages, install into a clean environment, run actual CLI
   workflow without project imports. Run the frozen three-strategy comparison
   across all four fixture formats and produce compact evidence and boundaries.
5. Report V1, preserve review as pending. Root assigns independent reviewers.
   Address V2 findings, then implement a measured and justified V3 improvement.

Review focus: missing/extra bytes in native frames; manifest path traversal;
corrupt objects that already exist during reuse; source changes during reads;
crashes between data and snapshot publication. Each has a direct executable
probe; a round-trip alone is insufficient evidence.
