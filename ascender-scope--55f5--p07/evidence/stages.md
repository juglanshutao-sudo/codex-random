# Stage ledger

## V0 · Can the geometry disagree with stored bounds?

Predeclared probe in an original binary font: one quadratic with analytically known maximum 750, one point-attached mark extending a 700-unit body by 120 and a nested copy raised 160. Generated eight glyphs with real TrueType component records, reloaded them from disk, expanded the coordinates and compared curve and control bounds. Run `python examples/make_fixture.py && python evidence/v0.py`. Observed 750 vs 1500 for the quadratic and exact 820 and 980 for the composites in [v0.txt](v0.txt). This establishes a way to measure static outlines. It says nothing about positioned marks or rendered pixels.
