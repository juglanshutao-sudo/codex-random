# P07 independent functional review

Reviewer `/root/p08` tested the frozen V1 tree `9293223447b729f63760d2b7ab150c955bcf47ad` (p07.sha). The reviewer did not edit the JATS implementation. Commands below ran with Python 3.12 on Linux.

## Reproduction

```sh
python3 -m unittest discover -s tests -v
python3 jats_thread.py examples/elife-00799-v2.xml --links
python3 jats_thread.py examples/galley.xml --links
curl -fsSL https://raw.githubusercontent.com/elifesciences/elife-article-xml/master/articles/elife-00425-v1.xml -o /tmp/review-article.xml
python3 jats_thread.py /tmp/review-article.xml --links --format json > /tmp/review-jats.json
printf '%s' '<article><body><fig xml:id="  a  "/><p><xref rid="a" ref-type="fig"/></p></body></article>' | python3 jats_thread.py - --links
```

The eight repository tests passed. The bundled editorial had four matched edges. The galley produced five errors, including separate diagnoses for a duplicated ID and a reference to it.

The independently downloaded eLife-00425-v1.xml was 251,468 bytes with SHA-256 `755b22ea2cf34c2eb295bae8522852e7e00db67aafab2b0dbdac03566deb7285`. Its two sub-articles exercised nested content. The auditor found 285 callouts, 302 target tokens, 298 matched and four untyped, with no errors. I independently evaluated every source XPath in lxml against the article. Each of the 302 queries selected one element. In a separate hand-written document a sub-article callout to a parent figure resolved and its missing second token failed. A sub-article reusing a parent ID produced both duplicate-ID and ambiguous-reference errors.

## Finding requiring correction

**Medium, false missing targets and duplicate suppression.** In the last command above the figure with `xml:id="  a  "` should own ID `a`. V1 returned exit 1, missing-target. The inventory reads the value delivered by Expat as-is. The XML ID specification requires normalization for this attribute even when no DTD declares its type. A second figure using `xml:id="a"` can consequently escape detection as a duplicate. Normalize XML ID values before indexing, then reproduce both single-owner and duplicate-owner cases. Preserve the narrow XML whitespace repertoire and Unicode name characters. [W3C XML ID, section 5 and appendix E](https://www.w3.org/TR/xml-id/)

**V1 disposition:** core editorial workflow succeeded on the two published articles. The normalization finding requires a fix and an independent retest.

## Independent retest

Against V2 `jats_thread.py` SHA-256 `dbeb9ee391ce6251491ee9f44f3b8f5afba5f6590de578a351daf0a5ab596c5d`, I reran the whitespace case above. It exited 0 with a matched edge. Adding a second owner `<fig id="a"/>` produced exit 1 with both `duplicate-id` and `ambiguous-target`. A normalized Unicode identifier `图甲` matched. The independently acquired eLife article retained the identical 302 edge records and findings from V1. The normalization finding is closed for this version.

## V3 profile check

The V3 runtime SHA-256 was `5365701d631e919ac4b1ed897544735f564777cbb0ff09cdd4a8c95e0e205754`. I ran both published articles with default settings and with `--profile pmc-xref --links --format json`. Their general profiles retained four and 302 edges and zero errors. The optional PMC profile reported three empty callouts on the editorial and 29 empty/multi-target findings in the larger article. A separate two-figure callout containing nested italic text resolved both targets under both profiles. Only the PMC profile flagged its multiple targets, and neither profile flagged its nested text as empty. Final functional review passes.
