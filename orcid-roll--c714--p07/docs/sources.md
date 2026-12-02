# Sources and data permissions · examined 2026-12-01 UTC

| Source inspected | Supported capability or need | Boundary addressed here |
|---|---|---|
| [ORCID identifier structure](https://support.orcid.org/hc/en-us/articles/360006897674-Structure-of-the-ORCID-Identifier) | The final character follows ISO/IEC 7064 MOD 11-2 and can be X. | A locally checkable transcription rule. It cannot establish ownership, issuance or accuracy of attribution. |
| [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) | Crossref exposes scholarly metadata from many depositors, including ORCID where supplied. The API supports work-level retrieval. | This offline tool reconciles byline evidence across selected works. It requires no service credentials. |
| [Crossref contributors guide](https://www.crossref.org/documentation/schema-library/markup-guide-metadata-segments/contributors/) | Crossref asks depositors to include ORCID whenever possible and describes personal and organizational contributors. It distinguishes authenticated deposits. | Keep depositor authentication evidence distinct from the local checksum and distinguish collective bylines. |
| [Crossref response format](https://github.com/CrossRef/rest-api-doc/blob/master/api_format.md) | The contributor schema documents given, family, ORCID, sequence and authenticated-orcid. | Sequence is often only first/additional. Store the original one-based array position to pinpoint the signature. |
| [OpenRefine reconciliation manual](https://openrefine.org/docs/manual/reconciling) | The documented workflow presents candidates and judgments for human review. | The CSV queue keeps traceable rows beside each ambiguous spelling or conflicting identifier. Operators can filter and inspect them offline. This tool does not offer interactive matching, scores, services or write-back. |
| [Crossref metadata reuse guidance](https://www.crossref.org/documentation/retrieve-metadata/) | Bibliographic facts are publicly reusable; Crossref also describes exceptions for abstracts. | The demo contains selected bibliographic facts and attribution. No abstracts, article text or figures are distributed. |

The three genuine records below show the concrete maintenance problem: 45 of their 63 author positions have no ORCID in this snapshot. This is a convenience sample, not a population estimate or evidence of customer adoption. Its purpose is to test that absent deposits never turn into name-only identity merges. Cross-script variants and same-name conflicts are exercised separately with fictional controls.

## Crossref fixture credits

The 2026-12-01 snapshot was supplied as a projection of public Crossref work records. It retains DOI, work title, complete author order and the supplied ORCID and sequence fields. The full author credits appear in examples/public-crossref.json and in the report. Authentication is unknown in this projection. These bibliographic records credit the work's original authors and the metadata furnished by their depositors through Crossref.

- Charles R. Harris and coauthors, *Array programming with NumPy*, Nature (2020). [Crossref record](https://api.crossref.org/works/10.1038/s41586-020-2649-2)
- John Jumper and coauthors, *Highly accurate protein structure prediction with AlphaFold*, Nature (2021). [Crossref record](https://api.crossref.org/works/10.1038/s41586-021-03819-2)
- Nicolas P. Rougier, Michael Droettboom and Philip E. Bourne, *Ten Simple Rules for Better Figures*, PLOS Computational Biology (2014). [Crossref record](https://api.crossref.org/works/10.1371/journal.pcbi.1003833)

The author-created examples/control.json and examples/clash.json are fictional. Its names, bodies of work and identifiers are test assertions only. These constructed identifiers were chosen solely for their check digits. No claim of registration, affiliation or identity is intended.

The project code, documentation and fictional controls are released under the included MIT License. The public work metadata retains the source terms described above.
