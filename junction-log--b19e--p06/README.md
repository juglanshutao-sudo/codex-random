# Junction Log

把 K 型热电偶记录仪的原始差分电压与同一时刻的端子温度，换算为热端温度。每行保留原始字段、冷端等效电势、补偿后的总电势与校验状态，可用表格软件重新打开。批次 20261201-b19e74a3，项目 P06。

For a Type K logger with external cold-junction sensing, enter the measured differential in millivolts and the terminal temperature in °C. Junction Log computes the hot-junction temperature and shows the voltage correction. An optional independent reference temperature supplies a signed residual at each calibration checkpoint.

## Run

Use Python 3.10 or later. All commands run offline with the standard library. Run them in this directory.

```sh
python junction_log.py reading 24.904 25 --anchor-c 623.5
python junction_log.py convert examples/logger.csv audit.csv --tolerance-c 0.1
python junction_log.py table --start -50 --stop 100 --step 25
```

The first command returns 1.000242 mV at the cold junction, 25.904242 mV after compensation, and 623.525631 °C at the hot junction. The second writes eight audit records. Four demonstrate a failed check or invalid measurement, so the example intentionally exits with code 1. Inspect the exported [example audit](evidence/sample-audit.csv). To export all 1,643 integer-degree reference values, run `python junction_log.py table > type-k-table.csv`.

## Logger CSV

Use a UTF-8 CSV with these case-sensitive field names. Other columns, including channel IDs, original timestamps and quoted operator notes, travel with their records.

| Field | Meaning |
|---|---|
| `measured_mv` | Signed differential EMF in mV with Type K polarity, after any ADC gain/offset scaling and before cold-junction compensation |
| `cold_c` | Terminal/reference-junction temperature in °C acquired for that row |
| `anchor_c` (optional) | Trusted hot-junction reference in °C, for example a calibration bath setpoint supported by a separate measurement. Blank skips this check. |

The output appends `cold_emf_mv`, `compensated_mv`, `hot_c`, `anchor_delta_c` (calculated minus anchor), `status` and `detail`. If supplied, `--tolerance-c` flags an absolute residual strictly above the chosen bound. It requires the anchor column in CSV mode. A checkpoint compares the result to its reference without adjusting the logger calibration.

| Exit | Result |
|---|---|
| 0 | All records converted and passed the requested checks |
| 1 | Results available with row flags. Valid intermediate values are retained up to the failing step. A failed anchor can still have a valid hot temperature. |
| 2 | Input, schema, syntax or I/O error. A failed batch leaves the previous output intact. |

Blank physical records are skipped. A mismatched field count, unclosed quote, repeated column name, empty file or clash with an audit field rejects the batch. Correct the source and run the same command again. A successful batch replaces the requested output atomically. An input/output alias is rejected. In scripts, handle exit code 1 to retain and inspect flagged data.

## Calculation and scope

Let E(T) denote the NIST ice-referenced Type K forward function. The output solves E(hot) = measured differential + E(cold). The implementation evaluates the two ranges of NIST Monograph 175, table 7.3.1 with Horner's rule and the specified Gaussian term above zero. The coefficients produce µV, converted once to mV. Bisection inverts the function on the sign-appropriate branch to a bracket narrower than 10⁻⁹ °C. The valid endpoints are −270 and 1372 °C. Full floating-point boundary values are checked before output formatting. A value rounded just beyond an endpoint is flagged as out of range. [NIST Monograph 175, §7.3](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf)

This model assumes standard Type K materials, correct polarity, isothermal terminal connections and a separate terminal-temperature reading for each voltage. Measurement uncertainty also depends on wire, sensor placement and ADC error. Output digits describe numerical reproducibility. The software has been verified against reference data and published worked examples on Linux with Python 3.12.14. No instrument was connected during verification.

## Workflow evidence and references

- A LabVIEW user asked why its scaling routine converts the terminal temperature back to an EMF before combining the channels. Analog Devices documents an actual two-channel acquisition design and a test where the terminal temperature changes while the hot junction is held fixed. This motivated exposing both intermediate voltages for each measurement. The calculations here start with the exported channels. [NI community discussion](https://forums.ni.com/t5/LabVIEW/Convert-Thermocouple-Reading-CJC-Query/td-p/4318040) · [Analog Devices, circuit 1 and table 2](https://www.analog.com/en/resources/technical-articles/cold-junction-compensation-in-thermocouple-guide.html)
- NIST's monograph supplies independent reference points in table 7.3.2 and the full Type K temperature domain in table 7.3.3. The checked implementation covers Type K only. [NIST Monograph 175](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf)
- Texas Instruments walks through a nonzero reference junction and the error produced by adding temperatures directly. Its 24.904 mV at 25 °C example is the first row of the demonstration and an external numerical check. [TI, A Basic Guide to Thermocouple Measurements, §1](https://www.ti.com/lit/an/sbaa274a/sbaa274a.pdf)
- The thermocouples_reference project documents a separate inverse example and a library interface for several thermocouple types. Its 1.1 mV, 23 °C example is reproduced in the logger. Junction Log adds a file-level review path for one thermocouple type with record preservation and recovery diagnostics. [thermocouples_reference README](https://github.com/NaniteWikipedia/thermocouples_reference_devel)

Sources above were consulted on 2026-12-01. Implementation and tests were written for this project using Python, csv, unittest and the linked technical sources. The example contains two published worked examples, a rounded NIST fixed-point value, and constructed QA cases. It is a replay fixture. Numerical reference facts are transcribed from the cited materials. No vendor software, sensor firmware or third-party source code is bundled.

## Verification and development record

```sh
python checks/probe.py
python -m unittest discover -v -s checks
```

V0 and V1 records, scope and open review work are listed in [development evidence](evidence/iterations.md). Project owner is the P06 implementer in batch 20261201-b19e74a3.

## 仪表误差范围

`python junction_log.py bounds 24.904 25 --voltage-error-mv .01 --cold-error-c .5` 将电压和端子温度的绝对误差上限沿单调参考函数传播，示例给出 **622.8121—624.2394 °C**。两个端点各自保留补偿后的电势与状态。越出标定范围的端点会返回行标志和退出码 1。这个范围描述用户给定的两种测量误差；热电偶线材公差和接点布置还需单独核算。[示例输出](evidence/ti-range.json)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
