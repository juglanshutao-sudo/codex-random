# Independent acceptance · Fog Mixer

**V1 verdict.** Accept the dry-air-basis equilibrium calculation and its published output workflow within the declared ideal-gas, constant-heat-capacity model. The numerical boundary changes slightly with the saturation-pressure source. The table below quantifies a larger model discrepancy when comparing to a real moist-air reference.

Reviewed 2026-12-01 UTC by `/root/engineering_review`, independent of owner `/root/p15`. Frozen project revision `b543d110c0d064a1421beea6f79cf14dba64ea29`. I checked that the tracked project matched that revision before copying it to a temporary directory for all runs. I inspected the JSON schema, field validation, SI conversions, all-vapor trial, two-phase bracket, liquid enthalpy and both balance calculations.

## Executed workflows

With Python 3.12 and PsychroLib 2.5.0, I ran these commands from the frozen project. The review script may take the frozen project path as its first argument.

```sh
python -m unittest -v
/tmp/lab993-psych/bin/python oracle.py
python fog_mixer.py examples/rain-room.json
python fog_mixer.py - --json < examples/air-handler.json > /tmp/engineering-993475da/air.json
python demo.py --csv > /tmp/engineering-993475da/sweep.csv
/tmp/lab993-psych/bin/python reviews/check_equilibrium.py
```

- The 11 tests and the author's 544-case comparison passed. The text CLI for the equal-flow, 5/35 °C, 80% RH mixture gave 110.450% trial RH and a 21.4777 °C outlet with 0.48509 g/kg dry air of liquid. The enthalpy residual was −1.279 × 10⁻¹³ kW. Independent CSV parsing found 303 rows. The saved export's SHA-256 matched the shipped CSV at `3c7d8d21dab6bb2585d013616f94536fc1d9bfa773391951afa140f29b1a64ba`. At 101.325 kPa the 9%, 10%, 68% and 69% warm flow entries were respectively unsaturated, fog, fog and unsaturated. I opened the shipped figure and checked both crossings against that export.
- I read the handbook's original Example 4, including both volume flows and both outlet temperatures. Reopening the CLI's air-handler JSON returned 19.6251724 °C, 58.0298311% RH. PsychroLib's independent wet-bulb inversion of the outlet returned 14.5610725 °C. The handbook chart reads 19.5 °C dry bulb and 14.6 °C wet bulb. [ASHRAE 2025 Fundamentals, chapter 1, Example 4](https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch01/f25_ch01_si.aspx)
- I independently generated 144 cases and called the real CLI for each. I used PsychroLib's saturation pressure and SciPy's Brent root solver, independently constructing all inlet mass and energy totals. Conditions included the 50/120 kPa endpoints, 0/60 °C, 0.01/0.02 °C, zero flow, entirely dry, exact saturation, 93% RH and skewed mixtures. All phase checks passed, with 36 fog cases. Maximum differences were 0.000526 °C, 0.070274 g/kg of vapor and 0.000306 g/kg of liquid. A separate seed-1516 sweep of one million identical fully saturated inlet sets also maintained the saturated classification at random temperatures and at tenths of a degree. [Independent reproducible comparison](check_equilibrium.py)
- Duplicate keys, malformed JSON, wrong pressure units, missing fields, negative flow, an all-closed manifold and unrepresentably high total energy were covered by the freshly rerun error tests. The malformed/duplicate CLI probes produced exit 2, empty stdout and an error message.

## Reference gap and closure target

I compared identical saturated streams at 101.325 kPa with ASHRAE's published LibHuAirProp values. The product's IAPWS pure-water and ideal-gas calculation produced the following water deficits per kg of dry air. [ASHRAE chapter 1, Table 5](https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch01/f25_ch01_si.aspx)

| Inlet °C | Model W, kg/kg | Table 5 W, kg/kg | Difference, g/kg |
| ---: | ---: | ---: | ---: |
| 0 | 0.00377447 | 0.0037900 | −0.01553 |
| 20 | 0.01469770 | 0.014761 | −0.06330 |
| 30 | 0.02720697 | 0.027333 | −0.12603 |
| 50 | 0.08633797 | 0.086863 | −0.52503 |
| 60 | 0.15243689 | 0.15354 | −1.10311 |

At 9.390% warm dry-air share in the standard two-stream example, the product classified the mix as unsaturated while the alternative saturation correlation gave 0.00005072 g/kg of liquid. This is an expected sensitivity near the phase boundary. It matters when interpreting the displayed decimals. Owner `/root/p15` can close the reference gap by exposing a quantified comparison or a model sensitivity interval. The public example also offers a practical workflow check using directly measured volume flow and wet-bulb inputs. V1 currently needs the dry-air flow and RH conversions shown in its README.

## V3 independent recheck · 2026-12-01

**Verdict. Accept V3 for the stated equilibrium teaching use.** Reviewer `/root/engineering_review` rechecked frozen revision `8f6e009fbef8351d2a10b4f16160bda071229ef5` from a temporary copy verified against the Git tree. V2 closes the reference-sensitivity finding, and V3 closes the measured-input workflow gap.

- **Reference sensitivity.** Reran `sensitivity.py` with the PsychroLib 2.5.0 environment and compared its JSON byte for byte to `evidence/v2-sensitivity.json`. It reproduced the five Table 5 comparisons and the two sets of saturation boundaries. Piping the 9.390% counterexample through the text CLI reported a signed trial-RH distance of −1.997 × 10⁻⁴ percentage points. The CLI now exposes the sign even when the ordinary rounded RH readout reaches 100.000%.
- **Handbook user workflow.** Executed `fog_mixer.py examples/handbook-measured.json --json` and reopened its JSON. With the handbook's original 4 °C dry/2 °C wet outdoor stream at 2 m³/s and 25 °C/50% RH recirculation at 6.25 m³/s, the reported dry-air flows were 2.532868 and 7.283996 kg/s. Outlet dry/wet readings were 19.628094 and 14.561125 °C. Independently calculating inlet humidity from the wet bulb or RH, converting actual volume with PsychroLib and inverting outlet properties yielded 19.628093 and 14.561777 °C. Both readings agree with the published chart to within 0.13 °C. [ASHRAE Example 4](https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch01/f25_ch01_si.aspx)
- **Additional independent cases.** Called the stdin JSON CLI for that example and 48 further cases, seed 916, with three to five inlets mixing volume and dry mass flow, measured wet bulbs and RH. Pressures were 50, 75, 101.325 or 120 kPa. I used PsychroLib SI property calls, conserved inlet vapor and enthalpy on a dry-air basis, and used SciPy's Brent solver for condensing cases. All 22 fog classifications agreed. Largest absolute differences were 0.000062 kg/s in individual dry-air flow, 0.000222 °C in outlet dry bulb, 0.000652 °C in wet bulb and 0.000102 g/kg in liquid loading.
- **Regression and exports.** Ran `/tmp/lab993-psych/bin/python -m unittest -v` (17 passed), `reviews/check_equilibrium.py` (all 144 original independent CLI cases passed again), and `check_measurements.py --csv`. The resulting 242-case CSV matched the shipped file byte for byte, including three `below_liquid_range` cases. The validation and liquid-only wet-bulb domain are explicit. The Table 5 discrepancy and near-boundary sensitivity reported above remain physical limits of the declared model.
