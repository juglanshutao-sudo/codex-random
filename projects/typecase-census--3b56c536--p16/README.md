# Typecase Census

A localization engineer can give Typecase Census the text of an offline document and a directory's worth of candidate fonts, then inspect the smallest bundle that covers every reachable Unicode scalar. The report lists missing characters, file digests and one private scalar for each selected face. This is a command-line audit for a fixed repertoire and fixed candidate files.

## Run the included case

From this directory, use Python 3.12 with the packages in `requirements.txt`. The code and all fixture fonts run offline. For a fresh environment, install the pins with `python3 -m pip install -r requirements.txt` or install them from a local wheelhouse.

```sh
python3 typecase.py solve --text 'abcdef!' \
  --font A=fixtures/A.ttf --font B=fixtures/B.ttf --font C=fixtures/C.ttf \
  --output /tmp/typecase-report.json
python3 typecase.py verify /tmp/typecase-report.json --text 'abcdef!' \
  --font A=fixtures/A.ttf --font B=fixtures/B.ttf --font C=fixtures/C.ttf
python3 -B verify.py
```

A covers `abcd`, B covers `abe`, and C covers `cdf`. The largest-gain greedy selection takes A, then B, then C. Exhaustive verification finds the unique two-face cover B and C. U+0021 is unresolved. B's U+0061 maps to glyph 1 in B and to no positive glyph ID in C. C's private U+0063 establishes the converse. [Complete example](examples/trap.json) · [Verifier output](evidence/trap-verification.json)

For your own bundle, repeat `--font ID=/local/path.ttf`. Quote arguments containing spaces. IDs are case-sensitive ASCII strings of letters, digits, dots, underscores and hyphens, up to 64 characters. Repeated IDs are errors. Distinct IDs can refer to equivalent or identical faces. The selected tuple uses ASCII lexicographic order to resolve equal-sized solutions.

- Use `--text-file document.txt` for a UTF-8 document. Every literal scalar counts, including whitespace, byte-order marks and final CR/LF. Text defaults to literal input. Select NFC, NFD, NFKC or NFKD with `--normalize` when appropriate for the downstream document.
- Use `--repertoire points.txt` for a UTF-8 list such as `U+0020, U+0061..U+007A U+1F642`. Tokens can span lines, `#` starts a comment and duplicate points collapse. Ranges are inclusive. The parser rejects reversed ranges, surrogate code points and out-of-range values.
- `--nodes N` bounds the exact search. Read `optimization.status`, `lower_bound`, `upper_bound` and `tie_resolved` before describing a result as final. Either status and an empty reachable union produce a successful audit. Invalid inputs and verification failures exit with status 2.
- Pass the complete candidate list to `verify`. An optional text or repertoire argument compares against an independent copy of the request. Without it, verification uses the explicit repertoire in the report. Verification opens and hashes the actual supplied files, replays the report, then reopens the selected faces to check positive and negative mappings. Up to 12 candidates it independently enumerates subsets. Larger cases disclose solver replay as their optimality check.
- `python3 typecase.py solve --help` and `python3 typecase.py verify --help` show all arguments.

## Compare an existing fallback order

Supply every candidate ID once in priority order. The optional comparison reports each face's newly covered scalars, the faces retained after removing zero-gain entries, and the changes in first provider when the selected bundle follows the same priority order.

```sh
python3 typecase.py solve --text 'abcdef!' --ranked-order A,D,B,C \
  --font A=fixtures/A.ttf --font B=fixtures/B.ttf --font C=fixtures/C.ttf --font D=fixtures/D.ttf
```

In this order A supplies a through d, D adds e, B adds nothing and C adds f. Ranked trimming retains A,D,C. The exact selection B,C needs one fewer file. Applying the same order to those two files changes the first provider of a through e. Both bundles miss the exclamation mark. Across all 24 orders of these four candidates, ranked trimming retained three files in 14 orders and two in 10. Five orders preserved every scalar's first provider when restricted to B,C. [Ranked example](examples/ranked.json) · [Every order](evidence/ranked-orders.csv)

On interrupted searches, `count_delta_vs_incumbent` compares the two feasible bundles. The `excess_over_minimum_bounds` interval measures what can be proved about ranked size relative to a true minimum. Pass the same `--ranked-order` to `verify` to check an independently supplied priority list. Signed reports include the order and the full comparison.

## Signed evidence

Supply an unencrypted Ed25519 PKCS#8 private PEM under your control using `solve --sign-key PATH --signature PATH`. The latter writes a detached 64-byte signature over canonical ASCII JSON, with keys sorted recursively, ASCII escaping, compact separators and no trailing newline. The evidence schema contains scalar labels, integers, strings, booleans, nulls, objects and arrays. Verification rejects duplicate object keys. Distribute the verification key through an independently trusted channel.

```sh
python3 typecase.py verify examples/trap.json --signature examples/trap.ed25519 \
  --trusted-key examples/demo-public.pem --font A=fixtures/A.ttf \
  --font B=fixtures/B.ttf --font C=fixtures/C.ttf
```

Use `--output` together with `--signature` to publish the report and signature as a pair. The writer stages both, rejects file aliases and restores prior contents after an ordinary replacement error. On POSIX, cooperating writers and signed verifiers use directory locks while replacing or reading the pair. A power failure or abrupt process kill between the two renames can require recovery from a previous copy. When sending the report to stdout, the signature is installed after stdout flushes. [Failure and retry evidence](evidence/publication-retest.txt)

The bundled public key is a demonstration key produced by `example_signature.py`. The corresponding private key existed only in memory. For your own reports, the key you trust determines whose evidence you accept. With no signature arguments the verifier explicitly reports `unchecked`.

## What a scalar witness establishes

Only a nonzero glyph ID in the preferred Unicode cmap counts. Controls, combining marks and variation selectors are ordinary requested scalars. A blank glyph with a positive ID, such as the fixture's space, counts. Format 14 variation sequences, normalization performed by a shaper, glyph appearance, script/language shaping, grapheme boundaries, CSS priority and cross-font cluster rendering are outside the coverage model. The independent check confirms optimum **face count**. File sizes, glyph quality, licensing and document rendering require separate evaluation. [Scalar example](examples/scalars.json) · [Search and evidence methods](docs/methods.md)

The audit supports single, uncompressed TTF/OTF sfnt faces. Collections and WOFF containers are rejected. Candidate and repertoire limits are 64 faces, 8,192 unique scalars, 64 MiB per font, 4 MiB per corpus or point file and at most 1,000,000 search nodes. The default budget is 100,000 nodes. Font parsing and greedy initialization occur outside the node count. Provide locally trusted, valid font files.

## Evidence and prior work

1. fontTools documents its preferred-cmap order and the absence of a usable Unicode map. Census records the chosen platform, encoding and format, binds bytes with SHA-256 and solves the bundle-selection problem. One conflicting fixture retains A only in its BMP map. Its preferred full-repertoire map correctly omits A. [fontTools cmap](https://fonttools.readthedocs.io/en/latest/ttLib/tables/_c_m_a_p.html) · [Raw probe](evidence/v0.json)
2. Fontconfig's `FcFontSort` ranks candidates by match quality and can trim later faces contributing no new Unicode coverage. This demonstrates the practical need for deduplicating a fallback list. Census accepts an operator-supplied priority order and applies incremental trimming only to requested scalars. It compares that result with exact minimum count and enumerates first-provider changes. Fontconfig supplies the separate capability to derive order from a match pattern. [Fontconfig developer reference](https://fontconfig.pages.freedesktop.org/fontconfig/fontconfig-devel/) · [Controlled trials](evidence/trials.csv)
3. CSS Fonts Level 4 specifies cluster matching and variation selectors. The fixture supplies separate mappings for e and a combining acute. NFC changes those two requested scalars to U+00E9, absent from that fixture. This makes the effect of normalization inspectable before a downstream rendering check. [CSS Fonts cluster matching](https://www.w3.org/TR/css-fonts-4/#cluster-matching) · [Verification suite](verify.py)

The system smoke report inspects DejaVu Sans locally. It covers A, precomposed é and combining acute and misses U+1F642 in the recorded bytes. The optional smoke test reruns when the same system font is installed. The seven generated fixture fonts are bundled and require no system font installation. [System report](evidence/installed-smoke.json) · [Iteration record](docs/iterations.md)

## Licensing and environment

Original code, documentation and generated fixture fonts are released under MIT. The fixtures use original simple triangular outlines and a blank space. fontTools uses MIT. Cryptography is dual licensed under Apache-2.0 or BSD-3-Clause. DejaVu's changes are public domain atop Bitstream Vera's license. The smoke test reads the system copy without redistributing its bytes. The references above informed the design. Tested with Python 3.12.14, fontTools 4.61.1 and cryptography 50.0.0. [Project license](LICENSE) · [Package pins](requirements.txt)
