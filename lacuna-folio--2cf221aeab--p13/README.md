# Lacuna Folio

Turn one passage into a family of erasure poems. Select specific word occurrences, score their line breaks, branch a second reading from the first, and see the two readings side by side in a concordance. Print each reading as a sequence of A4 plates.

![Tide table, an erasure poem from a ferry crossing](evidence/proof.png)

### Read the sample

Python 3.9+ with the standard library, a UTF-8 terminal and a filesystem with hard links. The sample passage and both poems were written for this project.

```sh
python3 folio.py poem examples/folio.json 'Tide table'
python3 folio.py poem examples/folio.json 'Paper watch'
python3 folio.py collate examples/folio.json
python3 folio.py print examples/folio.json 'Tide table' my-plates
./verify.sh
```

Open the numbered SVGs in a browser or vector editor and print at 100% on A4. The [sample plate](evidence/tide/plate-001.svg), [concordance](evidence/concordance.csv) and [plain poem](evidence/tide.txt) are included. The preview above was rendered from the delivered SVG with Inkscape.

### Make a reading

```sh
python3 folio.py init examples/source.txt original.json
python3 folio.py inspect original.json
python3 folio.py edit original.json 'Ferry' first.json --add 4-5,17-21 --break-after 5
python3 folio.py edit first.json 'Echo' second.json --from-edition 'Ferry' --drop 17-21 --add 63-64
python3 folio.py poem second.json Echo
python3 folio.py collate second.json > witnesses.csv
python3 folio.py restore second.json restored.txt
cmp examples/source.txt restored.txt
```

IDs start at 1. Comma-separated IDs or inclusive spans must increase in source order. The ledger carries every witness. A child initially inherits retained words and breaks. Dropped break markers disappear automatically. Supply a replacement list with `--break-after`, or an empty string to clear breaks. A break must follow a retained word with another retained word after it. Names allow ASCII letters and digits, interior spaces, underscores and hyphens, up to 40 characters. Use fresh paths for the CLI's output files and print directories.

### Read what changed

```sh
python3 folio.py apparatus examples/folio.json 'Tide table' 'Paper watch' witnesses.xml
```

The [sample apparatus](evidence/apparatus.xml) condenses the 71-word concordance to seven variant passages. Each TEI `app` records its source occurrence range and half-open UTF-8 byte span. Read the `lem` and `rdg` side by side, with sigla linked to named witnesses in the header. A `w` identifies a retained occurrence, an `lb` marks its author-selected break, and an empty reading means the passage is omitted. Identical readings yield an explicit agreement statement. The source ledger supplies the full base text. XML structure, anchors and reading replay were checked locally. Check your publisher’s TEI customization before interchange.

Compare the [Paper watch proof](evidence/paper-proof.png) with Tide table above. Both retain the occurrence “paper” at byte 291. The second reading adds a line break there; its apparatus entry covers that single word even though the two witnesses use the same letters.

### What the edition preserves

Each maximal non-whitespace run is one selection unit, including attached punctuation. For languages without spaces, the author can select an entire unspaced run. Tabs, repeated words, combining characters and original line endings remain byte-addressable in the ledger. Opening a ledger validates its segmentation, absolute byte spans, SHA-256 and witness selections. Comparisons use occurrence IDs, so replacing a word with the same word from elsewhere produces a visible change. The CSV reports keep/omit/break for each named witness.

SVG uses a uniform advance estimate, one erasure per omitted token and original newline boundaries plus chosen breaks. Repeated source whitespace collapses in print. Very long individual runs that cannot fit the measure fail explicitly. Font availability and complex-script shaping affect appearance. Source limit 500 kB. The complete ledger and concordance contain source words; print plates include public edition names, source hash prefixes, retained words and lengths of omitted tokens. Erasure here is a form of poetry.

### Sources and limits

The TEI apparatus describes several readings of one passage. Hypothesis anchors annotations in a source. The W3C distinguishes positions in text from byte positions. Those are documented editorial workflows; the combined poetry workflow is an original design. This tool targets a common fixed source. Critical editions that align independent witnesses after source revisions require a different alignment method. No source or code from the references was bundled.

- [TEI apparatus entry](https://github.com/TEIC/TEI/blob/dev/P5/Source/Specs/app.xml)
- [W3C Web Annotation model](https://github.com/w3c/web-annotation/blob/gh-pages/model/wd/index.html)
- [Hypothesis reader client](https://github.com/hypothesis/client)

See [design and research](DESIGN.md), [stage record](STAGES.md) and [test evidence](evidence/checks.txt).
