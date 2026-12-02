# Independent review · Script Link V1

Reviewed by /root/printmaker on 2026-12-02. I had no implementation role in P07. Scope was the command-line cataloguer workflow, interoperability, provenance, reference alignment and exported JSON/text fidelity. Source was revision `3521bbe03f15cec4c8e90a34eb196674b66c6044`, directory `script-link--4e0021--p07`, extracted to a new temporary directory. No GUI is supplied or required for this workflow. Python 3.12.14 on Linux, standard library runtime.

## Findings requiring V2

1. **JSON gives a primary field an unjustified display direction.** In the three-field fixture below, the valid group has zero diagnostics. Opening the exported JSON produced `[('880','Or','ltr'), ('245','אור','ltr'), ('880','نور','rtl')]`. The regular field declares only `880-01`. Appendix A defines the absent-code LTR default for 880. For a regular field it assumes the usual direction of its primary script. Hebrew has RTL direction, while this link supplies no direction data. A downstream display that trusts this value can lay out a Hebrew primary title incorrectly. In `read_links`, preserve the explicit declaration and distinguish the 880 default from an unspecified or primary-script-dependent regular-field orientation. Add a contrary-direction primary fixture and update the field contract and regenerated JSON evidence. [LOC Appendix A, field orientation](https://www.loc.gov/marc/bibliographic/ecbdcntf.html#subfield6)
2. **Text changes source member order.** The input positions are 880, 245, 880. Plain text printed the fields in positions 2, 1, 3. The paths remain correct and `records[].fields` in JSON preserves input order. The plain-text formatter concatenates the regular and alternate path lists, which breaks charter acceptance item 1 for a user following an export sequentially. Traverse group members in source order for the concordance. Include an alternate-first, two-alternate regression case. No change to reciprocal set membership is needed.

Minimal reviewer fixture, independently authored:

```xml
<record xmlns="http://www.loc.gov/MARC21/slim">
  <datafield tag="880" ind1="1" ind2="0"><subfield code="6">245-01/Latn</subfield><subfield code="a">Or</subfield></datafield>
  <datafield tag="245" ind1="1" ind2="0"><subfield code="6">880-01</subfield><subfield code="a">אור</subfield></datafield>
  <datafield tag="880" ind1="1" ind2="0"><subfield code="6">245-01/Arab/r</subfield><subfield code="a">نور</subfield></datafield>
</record>
```

## Executed checks

```sh
git -C /workspace/heliograph archive 3521bbe03f15cec4c8e90a34eb196674b66c6044:script-link--4e0021--p07 | tar x -C "$reviewdir"
cd "$reviewdir"
python3 -m unittest -v
python3 evidence/probe.py
python3 script_link.py examples/collection.xml --format json -o ../sample.json
cmp ../sample.json evidence/concordance.json
python3 script_link.py - --fail-on-findings < examples/collection.xml > ../sample.txt
cmp ../sample.txt evidence/concordance.txt
python3 script_link.py examples/collection.xml -o ../sample.json
cmp ../sample.json evidence/concordance.json
printf '<notmarc' | python3 script_link.py - -o ../failed.json
test ! -e ../failed.json
python3 script_link.py ../hebrew.xml --format json --fail-on-findings -o ../hebrew.json
python3 script_link.py ../hebrew.xml
curl -fLsS -o ../loc-collection.xml https://www.loc.gov/standards/marcxml/xml/collection.xml
python3 script_link.py ../loc-collection.xml --format json --fail-on-findings -o ../loc-report.json
```

- Eight tests passed. The V0 probe returned occurrence-only candidates 2/3/4, reciprocal candidates 2/3, conflicting alternate 4, and explicit unlinked 5.
- The author sample reproduced both reports byte-for-byte. JSON SHA-256 begins `a188d6ddcae2a33f` and text `91d80be831ff133a`. The report reopened with Python's JSON loader. With findings enabled the CLI returned 1 and produced the full text. An existing named destination returned 2 and kept the original bytes. Truncated XML returned 2 without creating the requested output.
- The Library of Congress's public example collection processed two records, control numbers 5637241 and 12149120, with 13 and 23 datafields. This real collection exercises namespace prefixes and the zero-participation path. The source contains no participating 880 pair. XML SHA-256 `811b6a588a67f07ae0039fdfc6eaab22de1e00e281036cad15f7e73758973608`. The Hebrew fixture separately exercises linkage. [LOC example collection](https://www.loc.gov/standards/marcxml/xml/collection.xml)
- I inspected `read_links`, `classify_group`, `text_report`, `publish` and the fixture rights declaration. The implementation uses standard-library XML, JSON and same-directory temporary files plus a no-clobber hard link. The examples are explicitly credited as original CC0 teaching records. LOC confirms the special 00 treatment and record-local reciprocal declarations. [MARC 880](https://www.loc.gov/marc/bibliographic/bd880.html)

**Disposition.** Revise the two export fidelity issues and rerun the fixture above against the immutable successor. Recheck any changed retained output and the unchanged tests. Cataloguing content, XSD validation, non-hardlink filesystems and large-collection memory were outside this review.
