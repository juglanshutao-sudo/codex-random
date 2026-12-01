# CF Lens

V3.0 · 地学 NetCDF 原码审查与报告复核命令行工具。把一个变量的原码、缺测判定和换算值放入同一张样点表，便于分析者与数据提供方复查。同一份内容用 SHA-256 标识，样点一律使用文件维序和零基下标。

## 一次温度排查

需要 Python 3.11+、NumPy 和 SciPy。在已有科学 Python 环境直接执行，独立环境可先运行 `python -m pip install -r requirements.txt`。以下命令在本项目目录下执行。

```sh
python cf_lens.py list data/example_2.nc
python cf_lens.py audit data/example_2.nc Temperature --point 1 --point 3 --out temperature-report
cat temperature-report/summary.json
cat temperature-report/samples.csv
```

官方样本原码 71 换算约 20.71；下标 3 的 9999 命中填充值。15 个格点有 14 个有效，变换后的范围约 20 到 30。CSV 中无效点的物理值为空。原样本没有单位，输出保留空单位。可以查看该命令的[汇总](evidence/v3-temperature/summary.json)和[样点导出](evidence/v3-temperature/samples.csv)。

`list` 打印变量名、存储类型、形状、维序和相关属性。将自己的文件和变量代入 `audit`。例如二维变量可重复传入 `--point 0,2 --point 1,3`。默认还会为每个原因选一个首次出现的点，`--per-status 0` 只导出指定点。CSV 的 `coordinates` 保存有同名一维数值坐标的维度读数和单位；时间保留文件单位。标量可用 `--point scalar`。输出目录应使用新名称。

## 把报告交给另一位分析者

`audit` 打印的 `report_id` 同时绑定 JSON 和 CSV 的完整字节。将此编号单独记入实验记录；交接时给同事源文件、整个报告目录与记录中的编号。复核需要系统 netCDF-C 共享库，例如 Debian/Ubuntu 的 `libnetcdf` 运行时（具体包名随发行版而定），或 Conda 的 `libnetcdf`。随附温度报告可离线直接验证。

```sh
python cf_lens.py verify data/example_2.nc evidence/v3-temperature \
  --expected-id 28dcafa9f7ff6c8bc826f46334c7674b7625542065afcd3987bbfcaf4445410e
```

复核先比较源文件长度和完整 SHA-256，按原取样计划重算全变量统计、决策属性、样点和坐标，再通过独立的 netCDF-C 读取器按下标获取每个样点的存储值。成功返回 JSON，分别报告全场复算数 `scanned_values` 与独立原码读取数 `native_sample_reads`。不一致返回状态码 2，并指出出错的汇总字段或 CSV 行列。执行过程只读，源文件可以改名。

不带 `--expected-id` 也可以复查数值与当前取样计划；若有人同时替换计划和所有相应样点，这仍是一份自洽报告。需要辨认交接时的版本时，用先前独立保存的编号。该编号只校验内容；人员与身份由交接记录提供。旧 V1 报告仍可复核统计和现存行，其 `sampling` 结果标注为 `legacy rows only`。

## 实际再分析场

NMC 气温样本包含 2920 个时次、25 个纬度与 53 个经度，共 3,869,000 个格点。全场有效，范围约 221.0 至 317.4 K。三个样点的独立原码为 24120、25289、29569，中间点坐标为北纬 45°、东经 265°，换算约 252.89 K。[样点](evidence/v3-air-report/samples.csv) · [复核结果](evidence/v3-air-verification.json) · [上游样本](https://github.com/pydata/xarray-data/blob/master/air_temperature.nc)

```sh
curl -fL https://raw.githubusercontent.com/pydata/xarray-data/master/air_temperature.nc -o air_temperature.nc
python cf_lens.py verify air_temperature.nc evidence/v3-air-report \
  --expected-id 8f7e0edab07efa412cb5e6c4bbb3e234539bf251f50fb228fe6a7407a5f71f07
```

## 如何复算

1. 读取存储类型与原码。对于声明 `_Unsigned=true` 的有符号变量，以同宽无符号位模式解读数据及判定属性；CSV 同时存储两种整数。对 NC_BYTE，宽有符号整型的显式范围按数值解释，同宽属性按原码位模式解释。在没有 `_Unsigned` 的旧文件中，宽整型端点超过 127 表示无符号意图；在判定域外的端点会报错。
2. 对原码依次判断填充值、缺测码向量、非有限数、低于有效下界、高于有效上界。使用精确相等并单独处理 NaN，边界值有效。缺少显式上下界时按 Unidata 附录 A 从填充值推导；没有显式填充值的 byte 使用全域。原码若命中多个条件，按上述次序计数一次。
3. 只对通过判定的原码，在 float64 中计算 `packed × scale_factor + add_offset`。结果溢出单独计数。JSON 记有实际选用的界限、所有判定属性、互斥计数、有效值物理极值。公式保留属性的实际二进制精度。
4. 用文件 SHA-256 与变量名定位源文件，以 JSON 的维序解释 CSV 的 `index`。比较源文件相应位置的原码即可复核。CSV 的 `selection=requested` 表示用户点名的样点。

## 范围与复现

V3 读取 NetCDF classic/CDF-1 和 64-bit offset/CDF-2 数值变量。输入采用只读内存映射，每次至多解码 `--chunk-size` 个值（默认 65,536）；哈希读取全文件一次，统计访问整个变量。NetCDF-4/HDF5、CDF-5、字符变量、曲线网格辅助坐标不在此版本读入范围。冲突或损失精度的范围属性会报错。此工具检查单个变量的数值解释，不颁发整个文件的 CF 合规结论。

```sh
python tests/pilot.py
PYTHONPATH=tests python -B -m unittest -v verify test_byte test_provenance
```

已实测 Linux x86-64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、netCDF-C 4.9.3。上游独立解码器 `scipy.io.netcdf_file(maskandscale=True)` 与 14 个有效温度逐点比较，另用手算网格检查上下界。在网格的 [0,3]，SciPy 返回 12.5，本工具按原始下限 0 拒绝原码 -1。两种工具在处理有效域时有可重现的差别。[立项与参照](docs/charter.md) · [样本来源与许可](data/README.md) · [V0 小试](evidence/v0-pilot.txt)

[独立 V1 评审](docs/reviews/independent-v1.md) · [V2 修复与 V3 核对记录](docs/iterations.md)
