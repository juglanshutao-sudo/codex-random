# Design and comparison

Slot P05, batch 20261201-13021313. The assigned project lead owns the project directory. The deliverable runs without accounts, network, installed packages or write access to the source dataset. Audit → trace → review → handoff supplies the publisher-facing workflow.

GBIF's IPT documentation describes validating presence and uniqueness of the core identifier during resource publication. GBIF's dataset validator offers publishers a trial dataset evaluation before publishing. Our inference is narrower: a local list of ambiguous and orphan extension rows with physical source coordinates can reduce repeated manual filtering across spreadsheets. We have measured row recovery on fixtures; publisher time savings have not been measured. Sources inspected 2026-12-01. [IPT manage resources](https://ipt.gbif.org/manual/en/ipt/latest/manage-resources) · [GBIF publishing documentation on the dataset validator](https://techdocs.gbif.org/en/data-publishing/)

| Reference inspected | Capability used as a target | Remaining difference |
| --- | --- | --- |
| [TDWG Darwin Core text guide, §§2–3](https://dwc.tdwg.org/text/) | Explicit zero-based core id/coreid, term defaults, table-specific formats, multi-location entities | Local archive subset; no remote URL or general schema-validation engine |
| [GBIF dwca-io, usage documentation and test corpus](https://github.com/gbif/dwca-io/tree/9ea2ce424c9d78f80e2b571045dcda2517065842/src/test/resources) | Read an authentic star archive with distinct extension layouts | Python batch reports for moderate files; Java library has wider format coverage |
| [GBIF IPT publication workflow](https://ipt.gbif.org/manual/en/ipt/latest/manage-resources) | Pinpoint missing or duplicate core keys before submission | IPT provides broader publication, metadata, and lifecycle management |

Challenges are preserving source coordinates through mixed encodings and quoted newlines, and representing all candidate parents when keys collide. Exporter variation is the main uncertainty. Acceptance requires a reproducible public archive, a seeded defect case, saved audit reopened by a separate process, verification of reviewer decisions against the same inputs, deterministic output, explicit input errors, and tests for quoted line spans. No prior slot inspected combined Darwin Core schema interpretation and ambiguous core identity propagation.

## Sample rights

The unmodified Draposa archive was created by Plazi from Torbjörn Kronestedt (2010), *Draposa, a new wolf spider genus from South and Southeast Asia (Araneae: Lycosidae)*. Its bundled eml.xml states “Public Domain” and “No known copyright restrictions apply.” No referenced media are downloaded or included separately. File SHA-256: `da7afc6c69ddc66cfb026d7c944db6fe320f3542b084caf3fbda3e72bc8b87b4`. [Pinned GBIF fixture](https://github.com/gbif/dwca-io/blob/9ea2ce424c9d78f80e2b571045dcda2517065842/src/test/resources/plazi/6632D8151686A3F8C71D4B5A5B1181A4.zip)

The estuary data and program were written for this project. Python's csv, codecs, zipfile, hashlib, argparse, unittest and ElementTree supply the runtime and tests.

A second real interoperability check used the GBIF Hershkovitz living whale fixture (ZIP SHA-256 `da27e24c6c2baea10e3f87cb0fa96d12751c62c10f2436622da72f3e37126249`). Auditing the unchanged ZIP returned 3,248 distinct core rows and 1,057 linked vernacular-name rows, with zero flagged rows. The fixture's EML rights field was empty, so only the counts and source link are included. [Pinned whale fixture](https://github.com/gbif/dwca-io/blob/9ea2ce424c9d78f80e2b571045dcda2517065842/src/test/resources/archive-tax.zip)
