# Citation Hop

Before sending a manuscript to a typesetter, find missing bibliography keys, resolve collisions between library exports and explain which records the manuscript actually requests. Each reported occurrence points to an exact citation ID in the parsed document, even when the same key occurs in several chapters or a footnote.

## Try a chapter merge

Run from this directory with Python 3.8 or later. The saved manuscript AST makes the demo runnable without a Pandoc installation. The sample survey, authors and titles are fictional.

```sh
python3 citation_hop.py samples/manuscript.json samples/library.json samples/merge.json
```

The editor sees two locations for the missing `harbor-2024` key, a `transect-2018` collision across exports, and the unused `archived-dune` record. An intentional metadata citation keeps `field-protocol` in scope. A literal key in code contributes zero references. This first audit exits 1. Inspect the saved [terminal session](evidence/v1.txt) or [machine report](evidence/report.json).

For the corrected edition, the editor selected one transect record, restored the harbor report and left the archived book out of the submission library. The resulting strict check exits 0.

```sh
python3 citation_hop.py samples/manuscript.json samples/reconciled.json --strict-unused
```

## Export a submission bibliography

When the missing harbor record is recovered, combine it with the original library. The command below writes three full records and leaves the unused dune book in the source library.

```sh
python3 citation_hop.py samples/manuscript.json samples/library.json samples/recovered.json --format csljson -o submission.json
python3 citation_hop.py samples/manuscript.json submission.json --strict-unused
```

Drops unused records, preserves source-library and record order, retains custom fields and decimal precision, and includes every supplied record for a parsed `nocite` wildcard. Missing or duplicate IDs block subset export with exit 1 and diagnostics on stderr. Adding `--strict-unused` also blocks export if a record would be dropped. The [demonstration export](evidence/submission.json) can be passed to Pandoc as a bibliography.

## Use your documents

Prepare one document with your normal reader and citation-producing filters. Export its JSON AST before applying citeproc. Convert each bibliography separately to preserve the provenance of each definition.

```sh
pandoc -f markdown+citations -t json chapter.md -o chapter.ast.json
pandoc -f biblatex -t csljson sources.bib -o sources.csl.json
python3 citation_hop.py chapter.ast.json sources.csl.json --format json -o preflight.json
```

Supply additional CSL-JSON files as further positional arguments. Repeated paths, symlinks and hard links to one physical library share one set of definitions and retain the first argument for location reporting. Distinct library files containing the same ID produce a duplicate finding. The CLI treats that list as the complete library and reads files only from the arguments. Paths or URLs in manuscript metadata are instructions for the renderer and must be resolved by the caller. A nonempty embedded `references` section produces an input error to prevent omission of local definitions. Export those records separately and prepare the AST without the embedded section.

The output file must be new. A completed report is published atomically via a same-directory hard link on filesystems that support hard links. Standard output is available everywhere. Input, validation and output errors go to standard error.

| Exit | Meaning |
| --- | --- |
| 0 | Completed audit, with no missing or duplicate keys. With `--strict-unused`, no unused keys either. |
| 1 | Completed audit found missing or duplicate keys, or unused keys under strict mode. Text and JSON formats include the report. Subset export prints its blocking findings on stderr. |
| 2 | Input, usage or output error. Read the diagnostic and retry. |

## Interpret the report

`occurrences` contains an entry per parsed citation record, including repeats. `role` distinguishes body, ordinary metadata and the top-level `nocite` field. `definitions` maps each normalized ID to all bibliography locations. A location consists of the file argument and an RFC 6901 JSON Pointer within that file. The pointer returned for a numeric definition addresses the original numeric value. It locates an AST or record field. Markdown line numbers require a source map.

`missing` lists distinct requested IDs absent from every library. `duplicates` lists IDs with multiple definitions, including collisions within one library. `unused` lists defined IDs with no request. A `*` citation inside `nocite` sets `wildcard`, clearing unused findings while preserving missing and duplicate findings. Ordinary text, code and literal `MetaString` values do not carry parsed citations. String IDs compare exactly, including case. Integer-valued numeric IDs in the signed 64-bit range match their base-ten string.

This checks Pandoc JSON API major 1 with a modern object-shaped AST, tested with 1.23.1. It validates the structural fields needed for reconciliation. It does not check publication metadata quality, CSL style rules, every node constructor or whether a DOI exists. Citeproc, template translation, embedded data and extensions can affect a final publication. Run the checker before rendering using the same prepared document and complete library inputs. The process keeps the parsed files and report in memory.

## Reproduce and review

```sh
python3 -B -m unittest discover -s tests -v
python3 evidence/probe.py
```

The probe, the fresh-AST integration and the five-case rendered-bibliography oracle use Pandoc. With Pandoc absent, the integration tests explicitly skip and the saved-AST tests still run. The [research notes](REFERENCES.md) give the observed workflow, upstream comparisons and limits. See [development evidence](STAGES.md) for the stages and review status.

Project P06, batch `20261201-c79237b0b4`. Project lead `/root/p06`. Source, original samples and documentation use the [MIT license](LICENSE). Pandoc is an optional external executable. Upstream sources are linked, and retain their respective terms.
