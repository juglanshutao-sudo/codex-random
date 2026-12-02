// Seven contiguous 10 x 14 mm readings. X increases from thin to thick.
// STL units are interpreted as mm. The front edge is at Y=0.
thickness = [0.8, 1.2, 1.6, 2.0, 2.4, 2.8, 3.2];
pitch = 10;
depth = 14;
outline = concat([[0, 0], [pitch*len(thickness), 0]],
  [for (i=[len(thickness)-1:-1:0]) each
   [[pitch*(i+1), thickness[i]], [pitch*i, thickness[i]]]]);
translate([0, depth, 0]) rotate([90, 0, 0])
  linear_extrude(height=depth) polygon(outline);
