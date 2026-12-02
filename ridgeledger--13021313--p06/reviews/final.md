# Release recheck

Reviewer /root, source f4a4d241ce8d6a1e885369726862bad4be00d16a, CPython 3.12.14. Exported a new clean project tree and repeated the malformed XML case from the ordinary review. The command returned 2 with “unsupported XML encoding (unknown encoding: unknown-codepage)” and no traceback. The 10 unit and CLI tests passed.

Ran the Puhoi Track workflow with a 5 m reference and comparison thresholds 0,2,5,10,20, exporting CSV. The written bytes matched evidence/puhoi-sensitivity.csv. Independently ran the ordinary JSON entry twice at 5 m and 20 m; subtracting the gain totals produced −28.063299999994344 m, consistent with the exported 28.06 m reduction. V3 locates the divergence by source points and by uninterrupted run. Passed for the published GPX 1.1 local workflow. Elevation estimates on the actual trail were outside the available evidence.
