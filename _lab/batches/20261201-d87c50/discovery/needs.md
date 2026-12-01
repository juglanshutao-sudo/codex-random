# Field notes for replacement projects P05–P07

The specifications, product guides and project sources below were inspected on 2026-12-01. Each fixture is an original proposed acceptance test.

## P05. Extract displayed frames from APNG

**Documented workflow.** APNG Disassembler exports individual PNG files for an animation. Its Node wrapper demonstrates invoking the command in an asset-processing script and describes blending and disposal to produce full-canvas 32-bit frames. An encoded frame can cover only a small rectangle, so exporting its raw pixels alone loses the rest of the displayed scene. [APNG Disassembler](https://apngdis.sourceforge.net/) · [Node wrapper usage and decoding workflow](https://github.com/vHeemstra/apngdis-bin#usage)

**Specific references.**

- Pillow exposes the displayed full canvas when seeking an animation frame. Its `default_image` flag tells consumers whether decoder index zero is a separate poster and animation frame zero starts at decoder index one. This supplies a pixel and frame-count comparison. [Pillow APNG sequences](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#apng-sequences)
- apng-js exposes the frame rectangle, delay, blend and disposal operations, and a canvas player. The distinction between frame image and player canvas is observable in its API. [apng-js frame and player](https://github.com/davidmz/apng-js#frame)
- The upstream apngdis command accepts an animation and optional output prefix. Compare its named PNG sequence with the extraction result on an animation whose default image belongs to the animation. [APNG Disassembler usage](https://apngdis.sourceforge.net/)
- The W3C defines SOURCE and OVER, and post-display disposal through NONE, BACKGROUND and PREVIOUS. BACKGROUND clears only the frame rectangle to transparent black. PREVIOUS restores its contents from just before composition. A PREVIOUS on frame one is treated as BACKGROUND. [W3C PNG, frame control](https://www.w3.org/TR/png-3/#fcTL-chunk)

**Bounded capability.** For the declared PNG color model and interlace support, compose sourced pixels into a transparent RGBA canvas, export the displayed image, then dispose the rectangle for the next frame. Count animation frames independently of an optional default poster. A manifest can preserve frame delays and offsets. If limiting a decoder to noninterlaced 8-bit RGBA, explicitly diagnose other encodings.

**Acceptance fixture.** Use a three-pixel row. Frame 0 replaces the canvas with three opaque red pixels and retains it. Frame 1 overlays a 50%-alpha blue pixel at x=1 and requests PREVIOUS. Exported frame 1 has red ends and an opaque maroon-blue center, approximately RGBA (127,0,128,255). Frame 2 replaces x=2 with opaque green and requests BACKGROUND. Exported frame 2 is red/red/green, proving prior restoration. Frame 3 replaces x=0 with transparent black and retains it. Exported frame 3 is transparent/red/transparent, verifying both clear and replacement semantics. Repeat with a separate opaque yellow poster preceding the animation and check that the poster supplies neither a frame nor a background.

## P06. Build a BGZF .gzi index and seek an uncompressed byte range

**Documented workflow.** The bgzip manual compresses the system word list, rebuilds its sidecar with `bgzip -r`, and extracts four bytes at offset 367635 without unpacking the whole list. This is a public example for generic text. The CLI takes a zero-based uncompressed byte coordinate. [HTSlib bgzip examples and options](https://www.htslib.org/doc/bgzip.html#EXAMPLES)

**Specific references.**

- bgzip documents a little-endian uint64 count followed by compressed/uncompressed uint64 pairs, BGZF's BC member-size field, and range extraction. Its reindex and byte extraction commands can supply a CLI compatibility check. [bgzip GZI format](https://www.htslib.org/doc/bgzip.html#GZI_FORMAT)
- HTSJDK can build, load, and write a GZI. Its source explains that the first (0,0) pair is implicit, and that a seek needs a compressed block address plus an offset within its inflated payload. [HTSJDK GZIIndex](https://javadoc.io/static/com.github.samtools/htsjdk/4.3.0/htsjdk/samtools/util/GZIIndex.html) · [HTSJDK first-block handling](https://github.com/samtools/htsjdk/blob/master/src/main/java/htsjdk/samtools/util/GZIIndex.java#L112-L137)
- Rust noodles' GZI implementation supplies numerical examples for origin and interior positions and finds the final boundary whose uncompressed coordinate is at most the requested offset. [noodles index query](https://docs.rs/noodles-bgzf/latest/src/noodles_bgzf/gzi/index.rs.html#14-42)

**Bounded capability.** Scan standard BGZF members, use their BC sizes and uncompressed sizes to build the sidecar, then binary-search offsets and inflate only the blocks needed to produce the requested byte range. Keep packed virtual offsets and absolute uncompressed offsets distinct. Ordinary gzip lacks BGZF boundaries. Report invalid sizes, truncated members or malformed index data explicitly. Indexing existing BGZF streams and writing them can produce different terminal bookkeeping in HTSlib, so use real byte reads to certify compatibility and specify the terminal-record convention before comparing sidecars byte for byte. [BGZF member specification](https://samtools.github.io/hts-specs/SAMv1.pdf#page=14) · [HTSlib index writer](https://github.com/samtools/htslib/blob/develop/bgzf.c#L2315-L2341)

**Acceptance fixture.** Encode three data blocks containing ASCII `abcd`, `EFG`, `hijkl`, followed by the standard empty EOF marker. Let the first two compressed member sizes be L1 and L2. The two mandatory data boundaries are (L1,4) and (L1+L2,7), with (0,0) implicit. Offset 3, length 6 must emit exactly `dEFGhi`. An exact boundary read at 7 of length 2 emits `hi`, and offset 12 with zero length emits empty bytes. Include a truncated member and a malformed index-length fixture. Compare the cross-block extraction to `bgzip -b 3 -s 6` when available.

## P07. Reconcile iTIP invitation updates and cancellations

**Documented workflow.** Sabre's incoming broker handles invitations, updates and cancellations against an existing calendar object. Mozilla's investigation of a real Thunderbird update failure explains why it retains the original incoming timestamp for comparing revisions. RFC 5546 separately covers cancellations that arrive before an invitation in store-and-forward delivery. [Sabre receiving iTIP](https://sabre.io/vobject/itip/) · [Thunderbird issue 1756547](https://bugzilla.mozilla.org/show_bug.cgi?id=1756547) · [RFC 5546, cancellation of unknown events](https://www.rfc-editor.org/rfc/rfc5546.html#section-5.2.1)

**Specific references.**

- RFC 5546 defines the event key, optional recurrence component and revision ordering. Higher SEQUENCE wins first. For the same sequence the later DTSTAMP wins. It distinguishes cancelling a series from cancelling one occurrence. [RFC message sequencing](https://www.rfc-editor.org/rfc/rfc5546.html#section-2.1.5) · [RFC cancellation scope](https://www.rfc-editor.org/rfc/rfc5546.html#section-3.2.5)
- Sabre/vobject shows how to create or update an object from an incoming scheduling message. Its broker gives a practical comparison for applied REQUEST and CANCEL transitions. [Sabre/vobject iTIP broker](https://sabre.io/vobject/itip/)
- Apple's archived CalendarServer contains separate routines for a new invitation, an update and a cancellation. Its implementation distinguishes removing an entire event from handling specific instances. [CalendarServer iTIP processing](https://github.com/apple/ccs-calendarserver/blob/master/txdav/caldav/datastore/scheduling/itip.py#L228-L310)
- Thunderbird records the message's received timestamp separately because local calendar bookkeeping can otherwise interfere with comparison to the organizer's updates. [Thunderbird revision investigation](https://bugzilla.mozilla.org/show_bug.cgi?id=1756547)

**Bounded capability.** Fold a local set of organizer-authored VEVENT REQUEST and CANCEL messages into an ordered ledger keyed by UID and optional RECURRENCE-ID. Compare numeric SEQUENCE, then UTC DTSTAMP. Preserve a cancellation with nonzero sequence long enough to recognize older requests, distinguish a whole-event cancellation from an instance cancellation, and handle repeated messages idempotently. Report contradictory messages with the same full revision key. An offline ledger does not need to send invitations, process attendee replies or evaluate recurrence rules. Document treatment of RANGE=THISANDFUTURE, local time zones, and multiple organizers.

**Acceptance fixture.** For UID A, feed a series CANCEL at sequence 3 before a stale REQUEST at sequence 2. The cancellation remains authoritative despite a later timestamp on the sequence-2 message. For UID B feed a master REQUEST at sequence 1 plus a UTC RECURRENCE-ID cancellation at sequence 2. The master remains active while the named instance is cancelled. For UID C supply two REQUESTs with the same sequence and different DTSTAMP values. The later timestamp's title wins. Duplicate that winner and permute all inputs to verify identical effective state. Input-order diagnostics may differ from the final ledger.
## Unified-diff relocation after source drift

**Documented need.** Yocto's recipe QA guide demonstrates how partial hunk context can land a change in the wrong location even when the result compiles. Its maintenance workflow requires checking the actual location of refreshed patches. A read-only locator can make unique moves and ambiguous matches visible before maintainers update a downstream patch. [Yocto patch-fuzz QA example](https://docs.yoctoproject.org/5.2.4/ref-manual/qa-checks.html#patch-fuzz)

**Comparative references.**

- GNU patch searches forward and backward from a guessed position and reports offsets. It can ignore edge context through fuzz. The worked description also explains why large offsets warrant review. [GNU Diffutils manual, section 10.3.3](https://www.gnu.org/s/diffutils/manual/diffutils.pdf#page=55)
- Git supports an applicability check without writing the working tree and defaults to preserving context. Run `git apply --check` as a second check on unique-match fixtures. [Git apply --check](https://git-scm.com/docs/git-apply#Documentation/git-apply.txt---check)
- Patchutils' `recountdiff` recalculates counts and offsets after manual edits. Its limitation when the first context line is removed illustrates why examining the current source provides different evidence. [Patchutils recountdiff manual](https://manpages.debian.org/trixie/patchutils/recountdiff.1.en.html#DESCRIPTION)

**Bounded capability.** Parse ordinary textual unified hunks and search the supplied current source for the complete old-side sequence of context and removed lines. Report source line numbers, offset and status. A unique occurrence can support relocation. Repeated occurrences remain ambiguous even if one is nearest to the old position. An empty old side has no search anchor. Keep input files untouched. A multi-hunk rewrite, if offered, also needs to account for prior line-count changes.

**Acceptance fixture.** Prepare a four-line old file, an interior two-sided change, and a new source version with two unrelated lines prefixed. The full old sequence should occur once at original line plus two. Repeat the same old sequence elsewhere to produce two candidate lines and an ambiguity diagnostic. Change one required context line to get a missing-match result. Compare source bytes before and after all runs.
