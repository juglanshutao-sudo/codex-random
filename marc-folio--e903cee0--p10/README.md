# Marc Folio · MARC 书目记录字节审校

A catalog editor can open a UTF-8 MARC21 batch, edit the fifth occurrence of a subject heading in JSON, and rebuild the exchange file. Marc Folio keeps the source field order, subfield repetitions, indicator blanks, and original Unicode sequences. Its byte map identifies the exact directory entry and field boundaries behind each value. If a record is damaged, a strict conversion leaves the destination intact. A separate salvage option extracts the records that still parse.

示例采用真实的《Escape from loneliness》书目数据。它有五个 650 主题字段和使用组合重音的法语题名。原件 1,123 字节，解码再编码的 SHA-256 与原件相同。给第五个主题增加本地子字段后，记录增长 18 字节，后续字段的指针随之更新。[原始数据来源与许可](examples/SOURCE.md)

## Try the complete workflow

Use Python 3.10+ and its standard library. From this directory, run the offline demonstration. Choose a new directory for `--out`, or omit it to run in temporary storage.

```sh
python3 demo.py --out /tmp/marc-folio-demo
python3 folio.py inspect /tmp/marc-folio-demo/damaged.mrc
```

The demo writes an edited JSONL file, the original reconstruction, an amended binary, a three-record damaged batch and the two surviving records. The inspect command reports a gap at byte 1154 and exits 1. Record three begins at 2246 and decodes independently. [Saved demo result](evidence/demo.json)

For a batch of your own, use these commands. Each JSON line is an entire record. The sample starts with the included source and checks the unchanged round trip with the system byte comparator.

```sh
python3 folio.py inspect examples/tournier.mrc
python3 folio.py decode examples/tournier.mrc /tmp/folio.jsonl
python3 folio.py encode /tmp/folio.jsonl /tmp/folio.mrc
cmp examples/tournier.mrc /tmp/folio.mrc
python3 folio.py decode --salvage /tmp/marc-folio-demo/damaged.mrc /tmp/intact.jsonl
```

Use `-` for stdin or stdout. Named outputs are replaced on success. Strict conversion validates the whole batch before publishing output, including when piping to stdout. Diagnostics from decode/encode go to stderr as JSON lines. Inspect writes a JSONL layout or damage description per span to stdout. Exit 0 means success, 1 means data errors (including a salvage run with rejected spans), and 2 means usage or I/O failure. The empty file represents an empty batch. Regular binary files are memory-mapped. Piped binary input and staged output require temporary disk space.

## Editing a field

The `fields` array follows directory order. Tags 001–009 carry a `value`. Other numeric tags carry two `indicators` and a nonempty ordered list of `[code, text]` subfields. Select repeated tags by occurrence and preserve the two indicator characters, including blanks. An edited 650 can look like this:

```json
{"tag":"650","indicators":" 2","subfields":[["a","Social Isolation."],["9","révision locale"]]}
```

The 24-character `leader` carries the original header. The writer recomputes record length (positions 00–04) and base address (12–16). If the physical order differs from directory order, `storage_order` lists zero-based indices into `fields`. For three entries, `[0,2,1]` stores fields zero, two, then one. Update that permutation when inserting or deleting fields. Removing the property opts into sequential storage. Duplicate keys, unknown properties, reserved delimiters and out-of-range lengths produce line-numbered errors.

## Reading a byte map

Offsets are zero-based. Start is inclusive, end exclusive. A field length includes its 1E terminator. The record end includes its 1D terminator. A directory entry's `entry` and field `start`/`end` are absolute file offsets. The record's `base` is relative to its leader and `data_start` is absolute. Each 12-byte directory entry contains a 3-digit tag, 4-digit field length, and 5-digit field offset relative to that base. The Library of Congress allows physical field order to differ from directory order. [MARC21 record structure](https://www.loc.gov/marc/specifications/specrecstruc)

| Component of the included source | Bytes |
| --- | --- |
| Leader | [0, 24) |
| 27 directory entries | [24, 348) |
| Directory terminator | [348, 349) |
| Field 240, combining accents | [642, 692) |
| Field 730, French title | [1036, 1086) |
| Record terminator | [1122, 1123) |

A damage report gives the rejected span, first diagnosed defect, byte offset and error code. At truncation, the offset can denote the first missing byte. The scanner retries after a record terminator and also looks for a fully decodable UTF-8 record where a missing terminator could obscure the next leader. Damage can erase original boundaries, so an interval may contain fragments of multiple records. The source remains the authority for manual recovery. [Full layout](evidence/layout.jsonl)

## Demand, references and scope

Harvard Library's staff import workflow directs catalogers to validate MARC data before loading it into Alma. A published account of HLM batch processing describes a metadata librarian validating incoming files, repairing reported problems and spot-checking records. These are concrete pre-load workflows. They establish the need for inspection and correction. Demand for this particular JSON dialect is an inference. [Harvard Library import procedure](https://harvardwiki.atlassian.net/wiki/spaces/LibraryStaffDoc/pages/43361749/Import%2BProfiles) · [HLM batch workflow](https://doi.org/10.1080/07317131.2024.2432094)

| Reference examined | Existing capability | What that comparison changed here |
| --- | --- | --- |
| [pymarc 5.3.1](https://pypi.org/project/pymarc/5.3.1/) | The reader exposes records and invalid chunks. Its writer accurately rebuilt the supplied catalog example. On the hand-laid permuted fixture it wrote the same semantic fields with different physical offsets. | Preserve physical permutation in a separate optional array and verify unchanged bytes with a second implementation. |
| [MarcEdit first recordset guide](https://marcedit.reeset.net/howto-editing-your-first-recordset) | MarcBreaker opens vendor MARC as mnemonic text, MarcMaker rebuilds it and MarcEditor supports catalog editing. | Carry the familiar break/edit/make workflow into a command line with stable error codes and byte positions for downstream scripts. |
| [Index Data yaz-marcdump](https://software.indexdata.com/yaz/doc/yaz-marcdump.html) | The utility converts ISO 2709, MARCXML and MARC-in-JSON, offers hex output, and reports record offsets with -p. | Put field-level spans and directory coordinates next to the recovered records. The smaller format set keeps the UTF-8 reconstruction contract testable. |

The supported profile is UTF-8 (leader/09 = a), numeric bibliographic field tags, two indicators, two-byte subfield identifiers and the MARC21 entry map 4500. A field can occupy up to 9,999 bytes including its terminator, and a record up to 99,999 bytes. Structural validation covers leader geometry, directory coverage, delimiters, indicators, subfield codes and UTF-8. Bibliographic meaning, required cataloging fields and MARC-8 transcoding belong to other tools. Only pymarc was run for interoperability. The other comparisons use the linked documentation.

## Verify and inspect the implementation

```sh
python3 -m unittest discover -s tests -v
python3 probe.py
python3 demo.py
```

[Fixture feasibility and original measurements](docs/iterations/V0.md) · [V1 evidence and independent reader check](docs/iterations/V1.md) · [Codec](marc.py) · [CLI](folio.py) · [End-to-end tests](tests/test_folio.py)

Batch 20261201-e903cee0, P10. Lead /root/p10. The registered acceptance targets are byte-identical reconstruction of a third-party record, independently checked offsets after multibyte edits and actionable diagnostics for a damaged concatenated batch.

## Trace a byte back to its field

`python folio.py locate examples/tournier.mrc 663` identifies the continuation byte at position 17 in the first subfield of tag 240, code a. Coordinates are absolute and zero-based throughout a concatenated file. `field_index` follows the directory order, so repeated tags keep distinct identities. The result distinguishes both indicators, delimiters, subfield codes and text. A position in a rejected span returns that span's diagnosis and exit status 1. [Complete sample component counts](evidence/byte-map.json)
