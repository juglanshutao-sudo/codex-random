# Independent visual and print review of Fold Alley V1

## Before opening the implementation

I examined the supplied desktop, phone and print images first. The desktop clearly reads as one sheet of paper opening into a street. The orange building and the selected row connect in the side panel. I can see where to adjust its depth, height and width and where to inspect a flat drawing. The 0/90/180 degree slider indicates the range of motion. On a phone the model and controls come first, with the lineup and form below. A scale mark and the selected building's height sit inside the model, but both are minuscule on the phone. I would use the numeric form to read dimensions there.

The print shows the same five façades, two red side cuts for each building, blue dash patterns and a 50 mm ruler. The main hinge has gaps where each building crosses it. Thin gray decorative rules and blue creases are close together at some folds. The separate paper sheet identifies cut, valley and mountain, but a reader picking it up alone has no indication of which face to view during folding or in what order to score, cut and raise the façade. The printed sheet also lacks the project name visible in the editor. The woodcut-like outlines, green grid and muted colors make the editor and print feel part of one tool.

## Operating the frozen revision

The independent Chromium run used revision 0e2d33ee09dde0bde69ead2759596d7508a8c384, a fresh profile and a loopback server. It used on-page controls, file choosers and native browser downloads. The probe creates its own six-building street and never calls editor model methods.

- I opened and closed the sheet through 0°, 37°, 90°, 145° and 180°, switched to Flat sheet, then returned to the model. The height callout keeps the selected building's nominal dimension through the rotation.
- On adding a bookshop, an overlapping placement was rejected with the names of both affected buildings and a 3 mm spacing requirement. Export remained blocked. Setting 80 mm height and 18 mm depth was rejected. Changing height to 79 mm succeeded at the exact 97 mm limit.
- I renamed the street, saved the editable file, removed a building and restored the file. A malformed-semantic JSON import reported an error and preserved the existing title and six rows. Refresh restored the project. No JavaScript errors occurred.
- Actual UI-exported SVG and PDF files contained the corrected six-building design. The outer cuts of the new bay spanned (263,26) to (263,123) and (289,26) to (289,123) in SVG millimetres. The native PDF had one 297.000 × 210.000 mm page and an independently measured 50.000 mm vector ruler. The print raster shows six façades and the new boundary-case building inside the page.
- Across widths of 320, 390, 720, 721, 950, 951 and 1280 CSS px, the selected height annotation ranged from 3.1 to 9.1 px. The 390 px result was 3.8 px. A 320 px viewport had a 321 px document width. A valid 64-character unbroken title filled 13 lines before the workbench at 320 px.

## Findings for revision

| Priority | First-use issue | Acceptance check |
| --- | --- | --- |
| Medium | A detached sheet has text abbreviations of line styles but omits printed-face orientation and the cut, score and reverse-fold order from the in-app guide. Its small gray engraving and blue fold lines are close together. | A maker with only a grayscale print can identify all three tool operations from samples, orient the page and follow the assembly sequence. |
| Medium | Selected height is 3.8 px in the 390 px phone workbench. Its readable equivalent sits below the lineup, far from the preview. | Provide readable selection and dimension information beside the phone workbench or in a fixed-size overlay. |
| Low | A 64-character title accepted by the editor can consume a phone screen. The format summary extends to the viewport edge. The exported page itself omits the street title. | Keep the preview easy to reach with long titles and identify the design on detached exports. |

Digital scale, geometry and print layout passed. No paper sheet was physically cut or folded during this review.

[Independent operating probe](visual-probe.py) · [Closed model](visual-closed.png) · [Raster of the actual exported PDF](visual-print-edited.png) · [320 px long-title boundary](visual-long-name.png)
