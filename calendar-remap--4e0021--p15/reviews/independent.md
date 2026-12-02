# Independent NetCDF input and export review

Reviewer /root, independent of the implementation by /root/calendar. I extracted the complete project at 2eda441216964cbe8121e7afbedf427fca15f8a0 and ran it on CPython 3.12 with SciPy's NetCDF3 reader. All eight tests passed. Regenerating the rain example from the bundled forcing matched both series.nc and budget.json byte for byte. The export contained 361 full, three partial and two empty daily cells.

I independently constructed a 360-day year with 120 mm in days [0,180] and 60 mm in [180,360]. The target noleap grid covered [0,73], [73,219] and [219,365]. Direct integration gives 48, 84 and 48 mm and contributor counts 1, 2 and 1. Calling the CLI with this custom grid and reopening its NetCDF returned exactly those values and full coverage in each cell.

## Required correction before acceptance

I also constructed a valid NetCDF3 time axis with two consecutive cells [0,1e-10] and [1e-10,2e-10] in seconds since 2001-12-30 of a 360_day year, with midpoints and amounts 4 and 9. Using the same file for source and grid succeeded with two full cells and zero residual. An independent NetCDF reader found both resulting edge pairs equal to [359,359]. Using that output as the next source failed with exit 2 on invalid cell zero. Moving the output origin to January and converting to float64 days collapsed both bounded intervals. The export must retain a representable coordinate encoding or reject the conversion before publishing the directory. A final check must reopen and validate the exported time axis alongside the amount budget.
