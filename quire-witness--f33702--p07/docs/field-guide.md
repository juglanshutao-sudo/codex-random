# Field record v1

Save UTF-8 JSON. Read the complete examples alongside these rules. The JSON object has version 1, an object title, a source dictionary (key → one-line citation or observation), and a nonempty quires list. Quire id is a unique text label. Reusing the same folio label is permitted. Cite an inspection sheet, repository shelfmark and locus, catalogue URL, or an explicit hypothesis on every material and relationship. Text is case-sensitive.

Each quire lists leaves in physical binding order including original positions known to be absent. Position equals array index plus one. The material ID is the position written as a string. Sources is a nonempty list of defined source keys. No labels are auto-numbered.

| Field | Values and meaning |
|---|---|
| status | present, added, replacement, missing |
| folio | Exact current leaf label or JSON null for an unnumbered or missing leaf. Use absent_folio for a documented catalogue label assigned to absent material. |
| material | singleton if independently established; unknown otherwise. An attested edge sets the output form to bifolium. |
| remnant | On a missing slot, stub means a surviving remnant, unseen means an inspection found no visible remnant, unrecorded means the witness gives no information. |
| absent_folio | Optional nonempty string on a missing leaf or on a replacement's original material. A catalogue may have reserved a number after the leaf was lost. Search with --absent-folio. The paper uses † for this label. |
| original | On a replacement, supply an object with remnant and sources. Its ID is e.g. 5.original. Its former conjugate can be recorded separately. |
| relations | Each object takes two distinct local material IDs under ends, certainty attested or proposed, and sources. Competing proposals may coexist. |

An attested pair uses each endpoint once. Proposals cannot consume an already-attested or singleton endpoint. A physically nested pattern can motivate an explicitly sourced proposal. Binding order alone creates no relation. If cataloguers disagree about a previously attested partner, downgrade to competing proposals before recording both views. An inserted singleton remains a binding position. A replacement occupies its predecessor's position. A loose slip outside the counted collation belongs in a citation.

In sheets.csv, if a precedes b, the outer spread reads b.v | a.r and the inner a.v | b.r in conventional left-to-right codex orientation. These are the two faces of a flattened sheet. In openings.csv each surviving a.v faces the next surviving b.r within its quire. Physical stubs in between remain noted; “opening” here refers to full surviving leaves. No assertion is made about orientation in rotated or right-to-left bindings, pasted surfaces, or how flat a particular leaf can open safely. The software does not link materials across quires.

Printable plates take ten ordered material rows at a time. Each bank shows at most eight explicit relations, ordered as in the input. Additional banks repeat the rows with the remaining edges. Arrowheads at a page edge indicate the same relation continues into another row range. The relation key below the diagram retains endpoint IDs and certainty. Materials or sources with lengthy names can be looked up in the complete CSV and JSON.

