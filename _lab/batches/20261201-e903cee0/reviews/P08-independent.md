# Axis Cabinet independent CLI review

Reviewer P13, source fc5dda786e, confirmed by path-scoped git diff. Worked on a private copy. Read axis_cabinet.py, the directory/fvar/avar/name reader, coordinate mapper, README and oracle.

## Observed workflow

All nine tests passed. I ran the bundled oracle from the private copy using FontTools 4.61.1. All 4,410 mapped values across 2,205 locations agreed, with maximum absolute difference zero. Saved CLI JSON for wght=250 wdth=85 and parsed it back. It contained wght normalized −0.5, mapped −0.6484375, and wdth normalized −0.4, mapped −0.4333251953125. An unknown axis returned JSON error and exit 2. These checks cover one production font and the supplied synthetic edge fixtures.

## Finding for the release audit

I located the first VariationAxisRecord from the file's own sfnt directory and fvar axesArrayOffset, then changed its four tag bytes from wght to A=1! in a private copy. Strict audit of this font reported [] and returned 0. Trying to map its displayed tag with 'A=1!=250' returned 2, invalid coordinate. The reader accepts all printable ASCII. The OpenType axis registry requires a leading letter and only letters, digits and trailing padding spaces. This fixture violates those syntax rules even without considering registration. A release check can report a clean result on an axis its own CLI cannot address. P08 owner should validate axis tag syntax, retaining valid mixed case, uppercase and padded tags. Recheck invalid punctuation, a leading digit, internal space, and real-fixture output. Independent repair verification is pending. [OpenType axis tag registry](https://learn.microsoft.com/en-us/typography/opentype/spec/dvaraxisreg)
