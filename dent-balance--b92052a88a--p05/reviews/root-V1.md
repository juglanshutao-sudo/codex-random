# Independent review of the V1 reed work sheet

Reviewer `/root` coordinated the batch and did not implement this project. Reviewed the committed source at `8afa9e08f217b9843a18e170e7a899eb9f043fa3` in an isolated Linux/Python 3.12 copy. Inspected parser, optimizer, row assignment, and output/exit paths in dent.py and ran the documented sample, verify.py, a skip-dent CSV export, and the following challenge.

## P05-1 · Failed planning can replace the previous work sheet

Starting from examples/studio-16.json, set ends to 21 and for each reed set usable_dents to 4, max_per_dent to 1. Write any existing work to previous.csv. Run `python3 dent.py impossible.json --format csv -o previous.csv`. The planner returns 3 and prints “No reed can hold this warp” yet previous.csv now consists of the six-column header. There is no usable construction sheet for this job. Silently replacing the last usable worksheet makes recovery at a physical loom harder. Protect an existing target on a no-solution operation and distinguish an explicitly requested diagnostic report. Check both preservation of a former successful file and the empty/new-output case.

## P05-2 · Metric jobs require manual conversion at the loom

For examples/metric-studio.json the actual terminal output is “2159/100 EPI … 700/127 in”. The source job uses ends per centimetre and a metric reed. It takes hand arithmetic to see that the chosen width is exactly 14 cm and the target density is 8.5 ends/cm. Display the requested units (or a clearly selected metric presentation) with readable precision while retaining the exact normalized values for machine use. Verify the inch workflow, non-terminating results and that rounded labels cannot change rankings.

The existing 2,448 small-optimum reference cases passed. CSV skip rows had empty first/last end indices as documented, and the 119-end case centered the 70-dent range beginning at dent 16. Physical fabrication is outside this validation. V1 needs correction and independent retest before release.
