# Wind Triangle

Recover wind over ground and wind over water from a synchronized masthead and navigation log. A crew reviewing a leg can trace each result back to its sensor reading, try an explicit through-water assumption, and project a saved true wind back to the vane.

## Run a leg

Python 3.10+ with its standard library. Run from this directory.

```sh
python wind.py recover examples/tidal-leg.csv --unit kn -o leg-trace.csv
python wind.py project leg-trace.csv --frame ground -o vane-replay.csv
python wind.py project leg-trace.csv --frame water
python wind.py recover examples/lasker.csv --unit m/s -o ship-trace.csv
python evidence/compare.py
python -m unittest discover -s tests -v
```

The first row in the worked sailing leg has the bow facing north, apparent wind 4 kn from ahead, ground motion 3 kn east and water motion 2 kn north. The saved trace gives **5 kn from 323.13° over ground** and **2 kn from north over water**. Reopening either wind in the matching frame gives 4 kn from ahead. The second log contains ten measured minutes from NOAA Ship Reuben Lasker. See [the source and comparison](evidence/references.md) and [saved output](evidence/lasker-trace.csv).

## Prepare the CSV

Use UTF-8 and one row per synchronized measurement. Keep unrelated columns for QC flags, timestamps and instrument IDs. Their original cell values, field order and every input row are carried into the result. A sample identifier can be a timestamp. Use the source field and any additional instrument columns to identify the actual instruments or dataset.

| Input | Meaning |
| --- | --- |
| `sample`, `source` | Nonempty sample and source labels |
| `heading_deg` | True bearing of the bow |
| `cog_deg`, `sog` | Vessel course and speed over ground |
| `awa_deg`, `aws` | Vane-relative apparent wind direction and speed |
| `ctw_deg`, `stw` | Optional **course and speed through water**, including leeway where measured |

All compass bearings are clockwise from true north, 0–360 inclusive. Convert magnetic observations before import. All input speeds share the required `--unit kn` or `--unit m/s`. The vane accepts degrees from −360 to +360. By default positive angles point to starboard and the instrument reports where wind comes **from**. A port-positive instrument that reports flow **towards** a direction, with its zero axis 12° clockwise from the bow, uses `--positive port --sense to --vane-zero-deg 12`. Each trace row records the conventions.

A zero speed permits an empty corresponding angle. With nonzero apparent speed the angle and heading are required. Positive SOG needs COG. Missing STW leaves water results empty. Positive STW with missing CTW leaves water results empty and marks `ctw_missing`. If an along-heading model is appropriate, add `--assume-water-along-heading`. Only rows that use it receive `heading_assumed`. Measured CTW takes priority. Zero STW yields a valid stationary water-motion vector.

## Read the output

Compass unit vectors are (east, north) = (sin β, cos β). The program rotates the sensor vector by heading and vane-zero offset, applies its wind-from or wind-to convention, then adds the vessel's velocity in each available frame. The two output vectors point in the direction of travel of the air. `*_from_deg` points back to the wind source and `*_speed_kn` is in knots. Exact calm has a zero speed and empty direction. Cancellation within 16 floating-point ulps of the larger operand is treated as numerical zero. At very low nonzero wind the reported direction can be highly sensitive to sensor error.

`project` reopens saved **true speed and direction**, subtracts the vessel motion and rotates into the recorded vane axes. Edit a copy of the true polar columns to project another wind scenario. Its outputs and the in-trace `replay_*` columns use original speed units and a canonical signed angle in [−180°,180°). A ground or water solution can therefore preserve a 350° reading as −10°. Empty projected speed means the requested frame was unavailable. Zero projected speed has an empty angle. `closure_kn` is the magnitude of the vector difference between the replay and the input apparent wind. It tests the arithmetic. The same biased heading can close perfectly.

If the log also contains an instrument's ground wind, supply `reported_from_deg` (clockwise from true north) and `reported_speed` (same unit as AWS). The trace computes signed recovered-minus-reported speed in knots, shortest signed bearing difference in degrees, and the magnitude of the vector discrepancy in knots. Available scalar differences are retained when the other reported channel is missing. A zero reported speed determines a zero vector even with a blank direction. Bearing error is empty for calm. See the [measured comparison](evidence/comparison.txt).

Malformed CSV, missing measurements needed for nonzero velocities, invalid units and nonfinite values produce a diagnostic and exit status 2. A failed run preserves an existing named result. Without `-o`, validated CSV goes to stdout. Water/STW measures vessel velocity relative to water. A scalar paddlewheel measurement may only capture the fore-aft component. The data preparer must decide whether to use it as a model, provide a measured water velocity, or omit water output. The CLI consumes aligned two-dimensional observations. It performs no resampling, mast-motion, heel, flow-distortion or north-reference calibration.

## Reproduction and ownership

[Worked trace](evidence/tidal-trace.csv) · [references, real workflow and data terms](evidence/references.md) · [iteration record](evidence/stages.md). The project owner is the Wind Triangle laboratory slot P16. The Python source, synthetic examples and tests are original work released under [MIT](LICENSE). Tools used were Python 3.12.14, unittest, CSV tools, shell, web research and ERDDAP HTTPS. No runtime packages or network access are required.
