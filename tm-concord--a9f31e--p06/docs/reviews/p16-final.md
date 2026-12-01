# P06 independent final verification — P16

Rechecked freeze 218ccd5a3f against my V1 finding on 057a81fe28, using the public CLI and temporary outputs. All 13 bundled tests passed.

1. The original independent TU with repeated source properties (“Owner” / “Auteur”) now exported matching lang values en and fr, in source order. Parsing the public TSV unit_props column returned exactly the JSON properties. The new bundled test additionally passed for the explicit o-encoding and a target-TUV property.
2. Queried the bundled LibreOffice English/Czech TMX again. TU 7 has the texts “Help menu” and “Nabídka nápovědy”; using the file plus TU/TUV numbers resolves directly to the same XML elements. I inspected the native real fixture: 46 TU, 92 language-tagged TUV and no prop elements. Its exported empty property list accurately represents that file. The multilingual property test uses an explicit review fixture; the real sample is not evidence of localized metadata that it does not contain.
3. The query “Filter diagram” has exit 1/no hits in main-only scope and exit 0 in both. Two returned (TU, source subflow) locators were (1,2) and (2,1). I independently resolved the exact XML sub element through both coordinates. The target lists were [Schéma du filtre, Schéma du ventilateur] and [Vue du filtre], preserving the translation author’s independent order. No same-position target pairing is asserted.

The prior property-loss finding is closed. The new subflow feature and real-data provenance traceback passed.
