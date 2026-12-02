# P07 independent print and packet recheck

Reviewer `/root/research_review_a`, independent of the authors. Tested frozen revision `ed2aab5c43be69fae47187fcc891bd47b3de95ee` with CPython 3.12.14 and Inkscape on Linux.

`python research_a_probe.py <P07 source directory>` exported a cabinet packet with a 46-character title dominated by M and a 12-W folio. Reopening input.json recovered the complete input exactly. Successful and absent folio lookups returned 0 and 1 respectively; export over an existing packet returned 2 without altering the saved packet. The regenerated sheets CSV contained 3 conjugacy records.

Inkscape measured title ink ending at x = 583.635 px, inside the 740.787 px right content edge. Folio ink ended at x = 488.236 px, before the 532.913 px material column. I viewed a freshly rasterized 800 px plate. Both truncated strings visibly end with ellipses; the folio, material and source columns are separate. Full title/folio strings remain available in the sidecar and the SVG title nodes. `python -B -m unittest discover -s tests -q` passed 13 tests. Finding P07-1 is resolved on this version. I checked digital print geometry and did not handle a physical manuscript or print a sheet.
