# Independent V1 review · Inline Vow

**Disposition: changes required.** Two independently constructed inputs returned 0 with a clear handoff despite a target-side span change that needs attention. The distributed positive and negative examples reproduced.

**Scope.** /root/deb, independent project owner from P14, 2026-12-02. Reviewed P08 inline-vow--4e0021--p08 at e36050ad531e4fedb973ce06234827405fcf2442 from the coordinator's clean archive at /tmp/p14-review-p08. CPython 3.12.14 on Linux. The checker is a standard-library CLI with original project examples under MIT. Read code, tests, opening and limitations in the README, example reports and license. Independently consulted the OASIS standard for overlap, source/target ID correspondence, addition/copying and segment-level requirements. [XLIFF 2.0 §§4.3.1.4, 4.3.1.21, 4.7.2.4.1, 4.7.7.1](https://docs.oasis-open.org/xliff/xliff-core/v2.0/os/xliff-core-v2.0-os.html)

## Executed checks

From the clean archive:

```sh
python3 -B -m unittest -v
python3 -B inline_vow.py examples/handoff.xlf --json > /tmp/p14-review-p08-handoff.json
cmp evidence/handoff.json /tmp/p14-review-p08-handoff.json
python3 -B inline_vow.py examples/needs-attention.xlf > /tmp/p14-review-p08-attention.txt
cmp evidence/attention.txt /tmp/p14-review-p08-attention.txt
python3 -B /tmp/p14-review-p08-cases.py
```

All ten shipped tests passed. Both cmp commands succeeded. I wrote fresh .xlf files, invoked the actual CLI as a subprocess and reopened each JSON report. For reproduction without the temporary driver, put the fragments below in a unit u within a file f in the OASIS namespace with version 2.0, srcLang=en and trgLang=fr; invoke `python3 -B inline_vow.py INPUT.xlf --json`. Wrap single-part sources and targets in segment s1.

| Fresh input | Exit | Observed |
| --- | ---: | --- |
| Additional ph with copyOf pointing to a source ph allowing copies | 0 | clear |
| Same addition pointing to a source ph with canCopy=no | 1 | violation, COPY_FORBIDDEN at the new ID |
| Two source phs sharing one originalData ref, one copyable and one forbidden; a third target ph uses that ref | 1 | review, ADDED_CODE; no invented lineage |
| Isolated sc moved inside a non-overlapping pc | 0 | clear, no diagnostic |
| Non-deletable closing endpoint moves to an earlier sibling segment | 0 | clear, no diagnostic |
| Sole new ph with id=c and copyOf=c | 1 | review, COPY_BASE |
| Truncated XML or wrong namespace | 2 | Diagnostic on stderr |

## Required fixes

1. **An isolated endpoint can cross a protected span undetected.** With the source and target below, target formatting starts inside p and can end only outside this unit. The source has k after p. A pc with canOverlap=no cannot enclose that partial spanning code. In validate_stream the active-span check runs only when closing a paired entry; isolated-open is never checked against p. Walk isolated starts and ends against active spans, respecting both relevant overlap permissions. Recheck isolated-open and isolated-close variants inside and outside protected spans and with permissive overlap.

   ```xml
   <source><pc id="p" canOverlap="no">A</pc><sc id="k" isolated="yes"/></source>
   <target><pc id="p" canOverlap="no">B<sc id="k" isolated="yes"/></pc></target>
   ```

2. **Required end moved out of its source segment still clears.** The pair remains balanced across the unit, but the target has contracted its covered range by one segment. The actual lineage was open s1→s1 and close s2→s1. compare excludes the close role when checking SEGMENT_LINEAGE. Under the product's new-target assumption, flag at least review with the two segment IDs when an endpoint migrates. Keep a normal cross-segment span with an unchanged closing location clear. Exercise both equivalent pc/sc-ec representation and explicit target ordering in the regression checks.

   ```xml
   <segment id="s1"><source><sc id="r" canDelete="no"/>A</source><target><sc id="r" canDelete="no"/>A<ec startRef="r" canDelete="no"/></target></segment>
   <segment id="s2"><source>B<ec startRef="r" canDelete="no"/></source><target>B</target></segment>
   ```

## Additional observations

A self-copy with a fresh id equal to its own copyOf gets COPY_BASE at review level. Such an entry cannot have a pre-existing base. Distinguish self-reference and closed cycles from a genuinely unresolved chain. The CLI already prevents a successful exit for this case.

The ambiguous fixture used originalData d, source a and b pointing to d, and target c with the same d. The conservative review is appropriate. Its JSON can be made more actionable by listing both candidate IDs, their permissions and the shared reference. A unique match should be tested separately from shared data, including a prohibited sole candidate. The reported conclusions cover source-anchored structural checks, without round-trip merging or schema-wide certification.

The shipped positive/negative examples and direct copy permission checks can be rerun unchanged. Acceptance after repair requires rerunning both new failing fixtures plus their legal neighboring cases and reopening the generated JSON to verify side, segment, code and severity.
