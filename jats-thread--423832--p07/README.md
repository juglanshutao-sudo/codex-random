# JATS Thread

期刊制作编辑可以在排版前检查 JATS 稿件的内部交叉引用。每条编辑意见都给出 XML 行列、可复用 XPath、问题目标 ID 和具体修订动作。编辑可先按顺序修正稿件，再运行同一条命令比较结果。

## Run

Python 3.8+ with the standard library. Run from this directory.

```sh
python3 jats_thread.py examples/galley.xml
python3 jats_thread.py examples/elife-00799-v2.xml --links
python3 jats_thread.py examples/galley-repaired.xml --profile pmc-xref --links
python3 jats_thread.py examples/galley.xml --format json --links > editorial-report.json
python3 -m unittest discover -s tests -v
```

The original reading-room galley has five errors among five callouts. Follow the two paths reported for the duplicate `lobby` ID, assign separate IDs, and point the ambiguous callout at the intended figure. The `table` callout currently points to a figure. Resolve the missing survey and the courtyard callout with the editor. The [repaired galley](examples/galley-repaired.xml) records one original editorial decision set. It identifies the two photographs, points the counts to their table, keeps the survey supplied by the author and splits the figure callouts for PMC. Its six edges resolve in both profiles. The distributed eLife editorial gives a clean general-profile example with four matched edges. An audit reads one article and writes its report to standard output. Use `-` to read standard input. Exit status 0 permits warnings, 1 means editorial errors, and 2 means input or invocation failure.

## How the audit works

Expat records owners and callouts in one pass. After the closing article tag the auditor resolves every XML-whitespace-delimited token in input order, including forward references. A multimap preserves duplicate owners. A wrong-type diagnosis requires exactly one owner. IDs are case-sensitive. Optional `--links` exposes every occurrence, including repeated targets and unchecked types. JSON contains stable codes, edge counts and locations. Columns and lines count from one at the opening tag. XPath positions count siblings with the same expanded name. Reuse the report's namespace map when evaluating a prefixed XPath.

The input root must have local name `article`. Its namespace defines the article vocabulary, so a MathML `xref` contributes no callout. Both bare `id` and `xml:id` are normalized before indexing. Invalid XML Name values and invalid NCNames for `xml:id` produce `invalid-id` errors. Owners from sub-articles share the document ID space. The strict target map is an editorial subset of JATS 1.4. For example, a `bibr` can point at a citation within a reference and a `fig` can point at a figure group. Missing, open-ended and unmapped types have status `resolved-untyped` when there is one owner. An unknown 1.4 type also produces a warning. A missing `rid` blocks editorial linking even though the general Publishing DTD allows it.

Select `--profile pmc-xref` for four additional rules from PMC’s xref guidance. Required linked text includes text inside child markup, such as a superscript. Each callout needs a type and one target ID, and PMC discourages an ID on the xref itself. The option checks these four rules while preserving every underlying ID resolution. The demonstration galley gives five errors in general mode and seven in PMC mode. The eLife editorial resolves every target but has three unlabeled author-note callouts under the PMC profile. These results describe the selected rules applied to this older publisher file. Comprehensive PMC Style Checker and DTD results require their respective validators.

External DTD files are never fetched. Character content that requires declared entities must be exported as literal Unicode or numeric references. Use a separate validating processor for DTD validity, accessibility and journal-specific compliance.

## Sources and production requirement

- Taylor & Francis specifies unique article IDs, multiple target IDs for range callouts and consistency between the declared and actual type. These are direct production requirements for an editorial preflight. We inspected its callout examples and implemented target-by-target resolution. [Publisher guide, 12 May 2025](https://jats.taylorandfrancis.com/jats-guide/topics/callouts-xref/)
- NISO JATS Publishing 1.4 documents optional `ref-type`, `fig-group`, alternatives for `bibr`, and `custom-type`. We inspected the value table, footnote example and IDREFS definition. [Type vocabulary](https://jats.nlm.nih.gov/publishing/tag-library/1.4/attribute/ref-type.html) · [Target IDs](https://jats.nlm.nih.gov/publishing/tag-library/1.4/attribute/rid.html)
- PMC prescribes separate xrefs in lists and further conventions for ranges. Its validation workflow distinguishes errors and warnings. The default general audit follows IDREFS semantics across publishers. [PMC element guidance, xref](https://pmc.ncbi.nlm.nih.gov/tagging-guidelines/article/tags/#el-xref) · [PMC file-validation workflow](https://pmc.ncbi.nlm.nih.gov/pub/validation/)
- The unmodified article in `examples/elife-00799-v2.xml` is *The eLife approach to peer review*, Randy Schekman, Fiona Watt and Detlef Weigel, eLife 2:e00799, © 2013 Schekman et al., CC BY 3.0. The XML declares Archiving DTD 1.1d3 and contains three footnote links and one bibliographic link. SHA-256 is `75a653fe6dbeb7def2adaf48f610b936e8db72e46a5b275c4d7cb95090856877`. [Article](https://doi.org/10.7554/eLife.00799) · [XML source](https://raw.githubusercontent.com/elifesciences/elife-article-xml/master/articles/elife-00799-v2.xml) · [License](https://creativecommons.org/licenses/by/3.0/)

## Evidence

P07 is owned by the JATS Thread project agent. The V0 probe tests whether preserving all owners catches a reference that would otherwise resolve to the last duplicate. Run `python3 evidence/pilot.py` and compare with [the recorded result](evidence/v0.txt). The original [galley](examples/galley.xml) and [V1 editing sheet](evidence/v1-demo.txt) show the end-to-end repair workflow.

## Verification and comparison

| Stage | Change and acceptance evidence |
| --- | --- |
| V0 | The [pilot](evidence/pilot.py) retained six forward-reference tokens including both figure owners of the duplicate ID. |
| V1 / 1.0 | Two-pass resolution, ordered per-token graph, namespace-qualified XPath and line-column editing sheet. Eight automated cases passed. [Demo](evidence/v1-demo.txt) · [tests](evidence/v1-tests.txt) · [hashes](evidence/v1.sha256) |
| V2 / 1.1 | The independent reviewer found a false missing target for `xml:id="  a  "`. ID normalization, duplicate detection after normalization and XML Name/NCName checks corrected it. The reviewer reran whitespace, collision and Unicode cases and compared the same 302 published edges. [Review](../_lab/batches/20261201-423832b170/reviews/P07-functional.md) · [10 tests](evidence/v2-tests.txt) · [XML ID normalization](https://www.w3.org/TR/xml-id/) |
| V3 / 1.2 | Four opt-in PMC callout rules distinguish structural resolution from delivery requirements. New diagnostics expose unknown controlled values. An independent lxml XPath engine resolved the emitted paths for both fixtures, a namespaced publisher variant and 20 mutations. [PMC galley](evidence/v3-pmc.txt) · [PMC editorial](evidence/v3-elife-pmc.txt) · [corrected galley](evidence/v3-repaired.txt) · [XPath results](evidence/v3-xpath.txt) · [14 tests](evidence/v3-tests.txt) |

Evidence was recorded with CPython 3.12.14, Expat 2.8.3 and, for the optional oracle, lxml 6.1.1 with libxml2 2.14.6. Reproduce the application tests with the command above. To repeat the independent XPath comparisons in an environment with lxml, run `python3 evidence/xpath_oracle.py`. [Final source and fixture hashes](evidence/v3.sha256)
