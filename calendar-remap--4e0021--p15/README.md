# Calendar Remap · 模式日历区间重映射

气候分析者可以把带时间边界的降水总量或区间均值转换到另一种模式日历。每个目标区间都附有有效覆盖率。完整区间可直接使用，有缺测的区间另外保留已观测部分。

**Charter.** Owner `/root/calendar`, slot P15, directory `calendar-remap--4e0021--p15`. Read one bounded time series in a CF-style NetCDF3 file. Align January 1 across calendars and linearly stretch each intervening year. Write a bounded target series and annual budget. Physical correspondence of storms across calendars is a modeling decision. Spreading a short pulse can reduce its peak.

**Acceptance recorded before implementation.** Preserve known sums to relative tolerance 1e-10 times max(1, annual absolute input). Keep a constant mean under a 360→366 stretch. Verify an exact pulse split and annual boundary crossing. Distinguish valid zeros, partial support and empty support, diagnose invalid calendars, units and overlapping cells, then reopen the delivered NetCDF and reproduce its budget. Use an independently formed exhaustive intersection oracle for irregular bins.

## Workflow evidence inspected 2026-12-01

| Source and direct observation | Design inference and comparison gap |
|---|---|
| CF 1.12 defines calendars, boundary variables and interval statistics, including precipitation sums and temperature means. [CF §§4.4, 7.1, 7.3](https://cfconventions.org/Data/cf-conventions/cf-conventions-1.12/cf-conventions.html) | Require time bounds and an explicit cell method. CF supplies the metadata conventions. Selecting a particular cross-calendar alignment is an analyst decision. |
| xarray converts individual timestamps and offers date or year alignment for 360-day conversions. Some dates may disappear or be filled. [DataArray.convert_calendar](https://docs.xarray.dev/en/stable/generated/xarray.DataArray.convert_calendar.html) | A storm on 30 February needs an auditable destination for its water. Intersect both cell edges and account for the deposited amount. |
| xclim interpolates day-of-year arrays from one annual day grid to another. [adjust_doy_calendar](https://xclim.readthedocs.io/en/stable/user_api/units_calendar.html#xclim.core.calendar.adjust_doy_calendar) | Interpolation serves climatological values. Applying it directly to totals need not retain an annual water budget. Track the integral and its coverage. |

## 快速运行

在当前目录用 Python 3.12 和 `requirements.txt` 中的 NumPy、SciPy 运行。输出目录必须是新的，父目录须存在。

```bash
python calendar_remap.py examples/forcing.nc rain --calendar proleptic_gregorian --years 2000 2000 --out /tmp/calendar-rain-run
python calendar_remap.py examples/forcing.nc temperature --calendar proleptic_gregorian --years 2000 2000 --frequency monthly --out /tmp/calendar-mean-run
python calendar_remap.py examples/forcing.nc rain --grid examples/temperature-monthly/series.nc --out /tmp/calendar-custom-run
python -m unittest -v
```

Open `series.nc` in a NetCDF reader. The named variable gives fully observed intervals. In the supplied daily rain edition, model February 30 contributes 1 mm on February 29 and 60 mm on March 1. The export contains 361 full, three partial and two empty days. [Rain budget](examples/rain-leap/budget.json) · [Monthly temperature budget](examples/temperature-monthly/budget.json).

| Output | Interpretation |
|---|---|
| Named series | Fill for partial or empty target cells. Valid dry days retain zero. |
| `known_component` | Amount assigned to the observed part (sum) or duration-weighted mean of its observed part (mean). Empty intervals have fill. |
| `coverage`, `contributor_count` | Valid target duration divided by full duration, and count of distinct valid input records. A gap between source records and an explicitly missing value both remove support. |
| `budget.json` | Annual known input, amount allocated before merging target cells, surviving input outside requested bounds, signed residual. For means the budget integrates the state over stretched target days. The export check independently reopens the output, reconstructs its integral and reports residual and tolerance. |

## Data contract and equations

One NetCDF3 file, `time(time)`, explicit `time.calendar`, `time.units` and `time.bounds` pointing to numeric `(time,2)` edges. Target grids obey the same axis rules. Cells have increasing centers and ordered half-open nonoverlapping edges. Centers may lie on either edge. Gaps, unequal widths, subdaily bins, cross-year bins and incomplete requested years are supported. Gregorian means *proleptic_gregorian*. Other supported calendars are `360_day`, `365_day/noleap`, `366_day/all_leap`. Epochs use days, hours, minutes or seconds since a four-digit ISO date, optionally with UTC time. Supported absolute extent is 0001-01-01 through 9999-01-01. Gregorian/standard mixed-calendar, nonzero time zones, packing, indirect dimension coordinates, leap seconds and multidimensional fields require preprocessing.

A series has exactly one `time` dimension. `time: sum` accepts `mm`, `m`, `kg m-2`, or `1`. `time: mean` accepts `K`, `degC`, `degree_Celsius`, `mm day-1`, `kg m-2 s-1`, or `1`. This is an explicit units vocabulary. A mean flux is treated as a state on normalized phase and retains its magnitude. An analyst who needs conserved physical water from a flux must first integrate each source interval into an amount. Fill, missing_value, valid range and NaN remove support.

Split both axes at every January 1. In each year intersect source and target intervals as exact rational fractions of their respective year lengths. If their intersection spans fraction `p`, a source amount `A` covering `d` whole source days contributes `A × p × source_year_days / d`. A source mean `M` contributes `M × p × target_year_days` to the numerator and `p × target_year_days` to the observed duration. This assumes uniform accumulation or constant state inside each source cell. A January-crossing source amount is divided by the entire cell's duration. A remaining gap contributes neither value nor support. Date events and maxima can shift. Internal rational arithmetic uses the decimal string representation of stored numeric inputs. Exports use float64.

## Reproduction, provenance and chronology

Original synthetic forcing and both output NetCDFs are included. Rebuild the source with `python make_example.py /tmp/calendar-forcing.nc`. These are artificial exercise data. The program, fixtures, test code and receipts were created for this project. NumPy and SciPy are external BSD-3-Clause dependencies distributed separately, with separate bundled-component notices in their distributions. This edition was run with CPython 3.12.14, NumPy 2.3.5 and SciPy 1.17.0.

- V0, 2026-12-01. The standalone rational pulse probe established the 1/61 and 60/61 split. [Probe receipt](evidence/v0.txt)
- V1, 2026-12-02. Added cross-year interval sweep, bounded NetCDF3 input and output, custom target grids, separate sum/mean semantics, missing coverage and reopened export budgets. Eight tests include an exhaustive independent integer-tick oracle over four calendar pairs, cross-year deduplication, failure diagnostics and custom-grid clipping. [Test receipt](evidence/tests.txt)
- Run `python compare.py` for a pulse comparison with same-date relabeling and linear interpolation between endpoint-aligned day-of-year coordinates. These are explicit local reference algorithms. The external xarray/xclim packages are documented workflow comparators. [Measured results](evidence/comparison.txt)
- Remaining comparison gap for a later edition: trace a disputed target cell to individual source indices, exact weights and source/target bounds. V1 stores counts and coverage.
