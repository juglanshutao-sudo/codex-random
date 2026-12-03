; Travel-settings prefix from PrusaSlicer test_vase.gcode lines 150-156; see SOURCES.md.
M73 P0 R17
M73 Q0 S17
M201 X1000 Y1000 Z200 E8000
M203 X200 Y200 Z12 E120
M204 S1250 T1250
M205 X8.00 Y8.00 Z0.40 E4.50
M205 S0 T0
; Independent, explicit 2 mm extrusion probe:
M83
G1 E2
