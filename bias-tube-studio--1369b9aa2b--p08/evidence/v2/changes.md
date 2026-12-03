# V2 · Reopen a cutting plan

The independent V1 review reproduced a lost −2 row plan after reloading in centimetres and found the sum of strip lengths easy to mistake for a continuous length. The corrected workbench saves each successful set of dimensions, unit, offset, selected component and trace step. Invalid intermediate edits keep the last valid document in memory and storage. A revert action restores the editable plan. Versioned JSON exports work across browsers; the importer validates the entire document before applying changes. If storage is unavailable, the interface directs the user to export.

For the −2 sample the longest open strip is 73.186 in; all five segments total 121.976 in. An uncut loop has no open strip. Verification ran on the actual file download, fresh reload, editable import, damaged inputs and damaged local storage. See browser.txt and source.sha256.
