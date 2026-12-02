# Primary reading, demand evidence and comparison gaps

Read before original V0 on 2026-12-02. After the execution environment was
replaced, the first three sources were opened again and their relevant sections
actually reread for recovered 1.0.1. Reading is not running: ns-3 and a real TCP
stack have not been used as experimental baselines. No copied source or figures.

| Primary source | Material actually read | Consequence and comparison gap |
|---|---|---|
| Mathis, Mahdavi, Floyd, Romanow, [RFC 2018](https://www.rfc-editor.org/rfc/rfc2018) | Official full text, especially receiver SACK generation and §5 sender scoreboard/timeout/reneging discussion | Track individual acknowledgments and retain sender storage until the left edge advances. Our single-frame ACK is irrevocable, unlike TCP's advisory SACK byte ranges and reneging. No claim of RFC 2018 implementation or TCP conformance. |
| Kurose/Ross, [author-hosted reliable-transfer exercises](https://gaia.cs.umass.edu/kurose_ross/knowledgechecks/problem.php?c=3&q=11&s=4) | SR receiver items 13–14, plus neighboring pipelining/GBN questions | Buffer gaps; re-ACK already delivered frames because the earlier ACK may be lost. Our tool adds actual binary files, trace replay and a falsifiable wrap witness. We did not read or reproduce the whole textbook. |
| ns-3, [3.44 TCP Model Library](https://www2.nsnam.org/docs/release/3.44/models/html/tcp.html) | §16.5.2.7 validation, .9 SACK/non-SACK scoreboard, .10 recovery overview | Separate loss/RTO/closure/byte tests and explicit model limits. This project is a compact SR laboratory; ns-3's congestion models, kernel validation and full socket lifecycle are outside our implementation. No performance parity/superiority claim. |
| Elz/Bush, [RFC 1982](https://www.rfc-editor.org/rfc/rfc1982.txt) | Original-session full text §2–5: finite arithmetic, half-space undefined order, small examples | Membership across wrap cannot be ordinary unsigned comparison. This DNS arithmetic source does not prove SR safety or disambiguate ancient packets. Epoch extension is our explicitly stated model choice. |
| Zeller/Hildebrandt, [Simplifying and Isolating Failure-Inducing Input, TSE 2002, authors' PDF](https://www.st.cs.uni-saarland.de/publications/files/zeller-tse-2002.pdf) | V3 actual reading on 2026-12-02: II.C, III.A–C, definitions 8–10, algorithm and its minimality discussion | Distinguish unresolved outcomes and one-change minimality from global minimum. We independently implement a bounded whole-intervention deletion search and require all final neighbors to be known non-target. The wire-guard policy and exact output predicate are project-specific choices, not a novelty claim or a transcription of the paper. |

## Observed need versus inference

The author-hosted exercises directly establish a teaching workflow about gaps
and repeat acknowledgments. ns-3's test inventory directly establishes protocol
engineering workflows for loss, RTO, outstanding bytes and closure. We infer
that replayable actual-byte counterexamples help focused learning/debugging.
That is a justified product inference, not an invented interview, adoption
measure, market estimate or commercial validation.

## Licensing / attribution

RFC documents remain subject to their RFC Editor/IETF terms; they are cited by
URL/authors with no reproduced text or code. The Kurose/Ross page identifies
copyright © 2010–2025 J. F. Kurose and K. W. Ross; its diagrams are not copied.
ns-3 documentation and code are not redistributed or relicensed here. Codex
Designer feat/codex-wish-native SKILL.md and design methodology were actually
read in the original implementation; its MIT workflow informed CLI/diagram
quality, with no copied UI assets. Production code, binary fixtures and rendered
event diagrams were authored for this project under its MIT LICENSE.

The Zeller/Hildebrandt paper is cited by authors, title and primary URL; its text,
figures and implementation code are not redistributed. The authors' archived
HTML page returned an access error during V3 reading; the authors' complete PDF
was successfully opened and the stated sections were actually read instead.

Selective Repeat is a known method. The explicit epoch extension and tooling
are not presented as new transport theory or an Internet deployment.
