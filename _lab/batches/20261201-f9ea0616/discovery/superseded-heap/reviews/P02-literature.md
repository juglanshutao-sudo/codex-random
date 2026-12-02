# P02 · Heap Tides · independent literature and inference review

Reviewed 2026-12-01 UTC by /root/history, independent of implementation. Input was heap-tides--f9ea--p02/PROTOCOL.md, SHA-256 `1f039d0e5040c0c47926f1c038aff91afe21af274a1c917f3ae6688ca3512dec`.

The OSTEP free-space simulator documents FIRST and BEST, address sorting, optional coalescing, explicit operation lists, and counts of searched entries. Doug Lea describes design tradeoffs involving metadata, bins and a special wilderness chunk. FreeRTOS heap_4 provides a concrete bounded allocator which merges adjoining free blocks. These establish why the experiment needs to specify its alignment, search order, split, tie and coalescing rules. The original deliverable is paired replay with cause-specific outcomes and a bitmap cross-check. No matching allocator experiment was identified among the 63 historical project READMEs. [OSTEP simulator](https://raw.githubusercontent.com/remzi-arpacidusseau/ostep-homework/master/vm-freespace/README.md) · [Doug Lea](https://gee.cs.oswego.edu/dl/html/malloc.html) · [FreeRTOS source](https://raw.githubusercontent.com/FreeRTOS/FreeRTOS-Kernel/main/portable/MemMang/heap_4.c)

The hypothesis is deterministically falsifiable for 48 capacity/seed pairs. All pairs offer identical object IDs to both policies. Different successes thereafter change residents and the classification of later refusals. The author received a request to cross-tab the outcome of the same offer (admitted, fragmentation refusal, capacity refusal) and report service and discarded bytes alongside the scoped primary result. Search-entry counts describe the specified linear searches. They cannot establish production allocator speed.

Independent hand control. For two address-ordered holes of sizes 8 then 6, offers 5 then 8 give first fit a refusal on the second allocation, while best fit succeeds twice. Offers 4,4,6 let first fit fill the 8-unit hole then allocate the 6-unit hole. Best fit first uses the 6-unit hole, leaving 2, then reduces the 8-unit hole to 4 and refuses the last offer with 6 free units. Both signs are therefore possible before aggregation.

**Status at preregistration review:** awaiting experiment outputs and author revisions for the final verdict.

## Independent numerical prediction

Before author V1 was available I recreated the generator from the stated RNG order, replaying the same immutable offer list into two address-cell arrays. At every birth I expired every cell whose resident's declared end tick was at or before that birth. I grouped remaining free runs in address order, placed each object at the start of the first qualifying run or the shortest (tie by lowest address), and classified failures by total free cells. No author code or output was used.

Across the 8,640 offers the independently measured same-ID classification table was:

| First fit / best fit | Admitted | Fragmentation refusal | Capacity refusal |
|---|---:|---:|---:|
| Admitted | 6,885 | 331 | 16 |
| Fragmentation refusal | 433 | 723 | 81 |
| Capacity refusal | 14 | 61 | 96 |

This predicts 1,237 versus 1,115 fragmentation refusals, a reduction of 122. Best fit wins 34 capacity/seed pairs, ties seven and loses seven. Of offers both policies refuse, 142 change cause. Independently executing the author program remains pending.
