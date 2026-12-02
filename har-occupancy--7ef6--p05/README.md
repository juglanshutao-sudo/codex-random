# 请求占时对照 · Overlap Clock

Compare two recorded page loads offline. For a performance engineer investigating “the requests took about the same total time, so why did the trace end sooner?”, this CLI measures how many milliseconds had zero, one, two or more requests outstanding.

## Start with a real capture

Python 3.10+ standard library. Tested on Linux with Python 3.12. From this directory run:

```sh
python clockhar.py compare examples/sequential.har examples/parallel.har
python clockhar.py compare examples/sequential.har examples/parallel.har --json
python verify.py
```

The included Chromium recordings cover one document plus three fetches each. In the first page the fetches run sequentially. In the second they are dispatched together. In this particular recording the request span fell from 362.567 ms to 125.682 ms, while cumulative request time fell by only 4.506 ms. The second trace spent 109.459 ms with three requests simultaneously active. See [full text](evidence/browser.txt) and [integer JSON](evidence/browser.json).

## Compare your own sessions

1. Record the same navigation twice with comparable cache, network and device settings. In Chrome DevTools open Network, record a load and export the listed requests as HAR (sanitized). Save the two files locally.
2. Run `python clockhar.py pages before.har` and repeat for the second file. The first column is a 1-based group number. Declared page IDs appear in log.pages order, followed by any undeclared groups in first-entry order. Records lacking a page reference form one distinct unassigned group. Group names, page titles, headers and URLs stay out of reports.
3. Run `python clockhar.py compare before.har after.har --baseline-page 1 --candidate-page 2`. Omit each side’s selector when it contains a single group. The CLI requires a selection for multiple groups. Use separate single-navigation exports if unassigned entries from several loads are mixed.
4. Read the span delta together with busy and idle. Positive change means more time in the candidate. Compare the histogram to see where parallelism changed. Check used/selected counts and phase coverage on both sides before interpreting phase sums. A phase tagged unavailable (−1) may be inapplicable, e.g. connection reuse. A phase with no measured values is shown as n/a.
5. Add `--json > comparison.json` for programmatic consumption. Durations and differences are integer nanoseconds, including phase sums and histogram values. Counts, concurrency levels and page numbers are dimensionless. Add `--strict` to reject incomplete intervals. Normal completion exits 0. Input, ambiguity and selection errors exit 2 on stderr. Help is available with `python clockhar.py compare --help`.

## What each measure includes

| Measure | Definition within the selected group |
|---|---|
| span | First usable request start to last usable end. Zero-duration requests anchor observed bounds. |
| busy / idle | Wall time with at least one / zero active requests. Their sum equals span. |
| overlapping_wall | Time with two or more outstanding requests, counted once. |
| cumulative_request | Sum of all request lengths; equals the concurrency-weighted histogram integral. |
| excess_concurrent_work | Cumulative request time minus busy time. Three concurrent requests contribute two excess units per wall-clock unit. |
| peak | Highest level sustained for positive time; zero for an entirely zero-duration group. |
| phases | Known cumulative times per phase and counts of measured, absent, exporter −1, and invalid values. SSL is a nested detail of connect and is never added to it. |

Starts are explicit-offset ISO timestamps (up to nine fractional digits). HAR numeric milliseconds are rounded to nearest integer nanosecond, ties to even. Duration values above 10¹⁸ ms, negatives and nonnumbers are invalid. Merge equal-time boundary events before advancing concurrency, so adjacent half-open intervals cannot create a phantom peak. Sorting distinct boundaries costs O(n log n) time. The JSON reader loads the full archive into memory, including payloads, though analysis uses only page membership and clocks. Files stay local.

A missing start or time excludes the entry from the entire analysis, including phase coverage; exclusion reasons can overlap. With no usable interval the CLI fails. Default partial results describe recorded usable requests only. Differences of known phase sums can have unequal coverage; a missing side produces a null delta. Sparsely populated histograms omit absent levels. Time before the first request and after the last request is unobserved. Outstanding requests can include queuing, cache service and waits. HAR alone cannot identify CPU utilization, physical bandwidth occupancy, causal dependencies, or user-visible page completion.

## Need and related tools

Sources inspected 2026-12-01. Chrome documents an established file export/import workflow, and Sitespeed describes comparing two waterfalls. A repeatable numeric partition could help a team compare recurring traces. The sources establish the workflows; time saved by this utility has not been measured.

| Reference and evidence | What to use it for / gap addressed here |
|---|---|
| [Chrome DevTools Network reference](https://developer.chrome.com/docs/devtools/network/reference/), “Save all network requests to a HAR file” | Capture and reimport recordings, optionally sanitizing headers. Overlap Clock starts from exported files and computes per-concurrency wall time. |
| [Sitespeed.io Compare](https://github.com/sitespeedio/compare), README comparison and configuration | Compare waterfalls and inspect request differences across HARs. This CLI gives numeric conservation identities and signed changes for scripting. |
| [Firefox Network Monitor](https://firefox-source-docs.mozilla.org/devtools-user/network_monitor/), overview | Inspect individual HTTP requests and durations in Firefox. This tool aggregates all selected requests without emitting their URLs or headers. |
| [HAR 1.2 timings](https://github.com/ahmadnassri/har-spec/blob/master/versions/1.2.md#timings) | Defines milliseconds, optional −1 phase timings and SSL inclusion in connect. Used as a format reference. |

The implementation, scripts and demo page were authored for this project. No comparator code, screenshots, site content or third-party HAR datasets are redistributed. The sample HAR files were recorded by Playwright using Chromium 156.0.8078.79 on 2026-12-01. All browser requests were fulfilled locally against the reserved sample.invalid name. Response bodies were omitted. This exercises a real browser/exporter against a controlled workload; it does not measure internet transport.

## Reproduce and inspect

- V0 challenged the interval kernel on coincident boundaries, overlap, idle, a zero-length anchor and random arrangements. [Pre-specified test](evidence/V0.md), [recorded result](evidence/v0.txt). Re-run with `python v0_probe.py`. One thousand seeded sets matched the raster oracle. Exporter behavior was still untested.
- V1 added parsing, separate page selection, diagnostics, phase accounting, two report formats and real browser fixtures. Run `python verify.py` to replay both CLI formats against frozen captures and exercise timezone equivalence, missing timings, sub-millisecond values, invalid input, strict rejection and privacy markers. [Raw verification](evidence/v1.txt).
- To create fresh recordings, install Playwright for Python and Chromium, then run `python record_example.py /tmp/overlap-clock-new` using a new directory. With Playwright-managed Chromium, install its browser with `python -m playwright install chromium`. The recorder uses system Chromium when available. Compare the fresh pair with the ordinary CLI. Numerical results vary with scheduling.
- Remaining scope: exporter-specific clocks can be coarse, multiple loads can lack page references, and full-document JSON parsing is bounded by available memory. The included capture pair covers one browser and one controlled load pattern.

## Review revisions and cross-clock experiment

V2 corrected a double-rounding failure identified in independent review. The initial decimal-to-nanosecond multiplication could round a value just above half a nanosecond down to an exact half. The converter now shifts the decimal exponent exactly before rounding once. Nine CLI regression cases use a rational-number oracle for both request and phase durations. [Review follow-up](evidence/revisions.md) · [V2 verification](evidence/v2.txt)

V3 JSON schema 2 adds `span_components`. The three signed terms are idle change, cumulative request-work change, and the negative change in excess concurrent work. Their sum equals span change. This arithmetic attribution can locate a change in the aggregate, but cannot establish causality. The original pair's −236.885 ms equals −13.339 ms idle, −4.506 ms cumulative work, and −219.040 ms concurrency credit. Phase coverage now uses **all selected entries** as its denominator, including any excluded clock records. `phase_coverage.*.complete_delta` is populated only for phases measured on every selected request on both sides. Even complete coverage can describe different request populations.

Run `python paired.py` for a second recorded experiment. On each of two fresh Chromium navigations we collected the Playwright HAR and the browser Performance Timeline from exactly the same document plus three fetches. Both clocks show a shorter parallel span (−266.983 and −266.300 ms). They disagree on peak counts (1→3 versus 2→4). The document’s Navigation Timing duration includes load completion while the HAR document entry measures its request; timer resolution and start alignment also differ. The timing-only Timeline projection supplies no HAR phase data. Its phase deltas remain unavailable even though its span comparison is usable. These are two timing interfaces in one browser; independent native HAR exporters from different browsers remain untested. The original scripts and four frozen inputs are in this project. `record_example.py` now records both sources into the supplied new directory. [Paired raw output](evidence/paired.txt) · [V3 verification](evidence/v3.txt)
