"""V0 feasibility inputs, reproducible with the released integration kernel."""
from geometry import analyze, read_contours

unit = [[0,0],[1,0],[1,1],[0,1]]
for name, paths in [
    ("rational bow tie", [[[0,0],[3,2],[0,2],[2,0]]]),
    ("double circuit", [unit*2]),
]:
    result = analyze(read_contours({"contours":paths}))
    print(name, result["cuts_y"], result["area_by_winding"], result["disagreement_area"])
