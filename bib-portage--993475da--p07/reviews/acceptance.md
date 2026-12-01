# Independent acceptance · Bib Portage

**Reviewer** `/root/practical_review`, independent of `/root/p07`. Frozen V1 `7add4b85331ae63b47b64c53841a029790706465`, 2026-12-01 UTC. **Outcome: changes requested.** A legal BibTeX spelling silently loses an entry in wildcard exports.

JabRef documents extracting the citations of one AUX job. CTAN's bibexport addresses bibliography delivery, while Patashnik's BibTeXing describes cross references and database commands. I inspected those sources, the scanner, closure and ordering logic, provenance output and sample manuscript. I used the real classic BibTeX executable to test whether an isolated submission retained the original bibliography. [JabRef](https://docs.jabref.org/advanced/newbasedonaux) · [bibexport](https://ctan.org/pkg/bibexport) · [BibTeXing](https://tug.ctan.org/biblio/bibtex/contrib/doc/btxdoc.pdf)

## Fresh execution

- Ran `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`. 18 tests passed in 0.975s, including `xampl.bib` tests. Ran `python -B examples/reproduce.py --save /tmp/lab993-pr-review/tex-demo`. The original and isolated export produced equal BBL SHA-256 `3d12f561b5e2ffdca9d35c907f439b949c023e3794219704e0731e78c7035f31`; the two compiled PDFs' extracted text SHA-256 was `baf031c427267dea64078b7642bcbc80f22c27711a25b06b52b7434a083cd512`.
- Constructed a second two-file AUX job, with one citation in the root and one in `sec/end.aux`. Wrote separate abbr and lib databases, with two cited proceedings papers sharing parent conf25, one parent key from `stem # "25"`, a journal macro, global preamble, one private entry and an unused macro. Ran the real extraction CLI. JSON manifest included six records: stem, venue, preamble, one, two, conf25. Independently read all six source byte slices and matched every per-record SHA-256 and the whole export digest. Unknown/private content was absent. Ran `bibtex top` separately in the full directory and in a second directory holding only AUX files and references.bib. Both exited 0. Their 300-byte BBLs were identical, SHA-256 `97ea002a23865fdccb62cdf7a53de16a757291154f377855f4550d2d420f3b97`.
- Reusing the first bundle path returned 2 and preserved its bytes. A child pointing to missing parent “missing” returned 2 with the source file, line 1 and child key; no output directory appeared. Session fixture and reproduction script are under `/tmp/lab993-pr-review/r07.py`.

## Blocking reproduction and closure

Use this complete UTF-8 source with plain.bst and a root AUX citing either x or the wildcard:

```bibtex
@ misc{x,author={Able Fox},title={X},year=2024}
@misc{y,author={Bo Gale},title={Y},year=2024}
```

Classic BibTeX 0.99d accepted the database and included x. For citation x, the extraction CLI returned 2 with “top.aux:1: missing cited entry 'x'”. For wildcard, extraction exited 0 with only y. The isolated subset compiled cleanly but had one bibitem while the full database had two. A newline between @ and misc also yielded a false missing-key error. Close when the scanner recognizes classic BibTeX command whitespace, preserves that original span, and direct/wildcard extractions compile identically to the full database. Cover string/preamble forms that use the same scanner path.
