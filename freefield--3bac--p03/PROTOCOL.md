# Freefield | experiment protocol 1

Frozen before allocator implementation or seeded runs. This is a prospective design for a finite panel. A claim about the workload distribution or a production heap requires additional evidence.

## Question and decision

Does best fit strictly reduce mean fragmentation rejections relative to address-ordered first fit in *every* tested mix and capacity? The unit is one complete trace. For each paired trace let D = 1000 × (best fragmentation rejections − first fragmentation rejections) / number of offered requests. Report the arithmetic mean D in each of six strata. Support requires six strictly negative means. A zero or positive mean in any stratum refutes the all-strata claim. Report partial directional agreement and counts of negative/tied/positive paired traces. No significance or population claim is attached to this finite, fixed seed panel.

Also tabulate capacity rejections, total rejections and accepted size. Fragmentation rejection means total available units ≥ requested size but largest free interval < requested size immediately before the request. Capacity rejection means total available units < requested size. Neither count alone describes total service. Occupancy is policy-dependent after the first outcome divergence.

## Fixed design

- 64 seeds, integers 0–63; 320 offered requests per seed; one arrival per integer tick, starting at 0. Identical trace under capacities 64, 96, 128 abstract units and both policies. Start empty and drain all departures after the final arrival. No burn-in. Each trace has 640 events.
- Mixed family: draw size uniformly from 1–12; choose a long life with probability 1/4 (integer life uniformly 18–36 ticks) or short life (1–8). Size and life draws independent. Phased family: each run of 32 arrivals starts with 8 anchor requests (size 3–8, life 32–48); the remaining 24 transient requests have size 1–15 and life 2–9. Uniform integer bounds inclusive. Distinct random-stream seeds per family, 2 × seed plus 0 for mixed and 1 for phased, using Python random.Random and randint/randrange.
- Object IDs are unique. Life interval is [arrival, departure). Schedule every expiration before any policy sees the trace. At a tick, release in input order before arrivals in input order. Each policy releases its own successful placement, and logs an ignored expiration for its own failed request. No retries or future requests conditional on admission.
- Integer cells, one fixed contiguous arena, exact sizes, zero alignment/header overhead, no movement or heap growth. Split chosen interval from its low end; immediately coalesce all touching holes on release. Best fit selects smallest fitting hole, lowest start on ties. First fit takes lowest fitting address.
- Check V0 by hand on holes of lengths 6 and 4 separated by a live 1-cell guard. Request 4 followed by 6 while guard lives. First fit fragments, best fit succeeds. Release the 6-cell request independently, check local state and full drain. Include separate low-free-space rejection. A disagreement invalidates the experiment until repaired.
- Validate the resulting ledger against a separately represented occupied-cell oracle on generated and crafted cases. Save the full request streams, per-seed paired raw counts, configuration and aggregate report. Document Python version and a byte-for-byte regeneration command. Any extra analysis conducted after examining results is exploratory and marked as such.

## References read before running

1. Arpaci-Dusseau & Arpaci-Dusseau, OSTEP chapter 17, opening example and §17.1–2. The two 10-unit holes around an occupied block establish an independently checkable rejection; splitting and immediate two-sided coalescing define the mechanism. The fixed, nonmoving heap approximates only the chapter's simplified model. [Chapter PDF](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf)
2. Ravenbrook, Memory Management Reference, §2.1. Address order and increasing-size order pick different first-fitting blocks. The experiment preserves address ordering for coalescence and explicitly implements the two selection rules and deterministic ties. [Allocation techniques](https://www.memorymanagement.org/mmref/alloc.html)
3. Doug Lea, “A Memory Allocator,” author’s historical design article, Algorithms / Boundary Tags / Binning / Locality preservation. Its coalescing and smallest-first searches motivate the isolated placement comparison. Historical dlmalloc includes bins, headers, oldest-first ties and locality heuristics; the present experiment does not measure that allocator. [Author’s article](https://gee.cs.oswego.edu/dl/html/malloc.html)

Sources consulted as documentation, none of their software or assets redistributed.
