# Bottle Flags · 瓶采质量账

瓶采海洋调查的一次闭瓶能同时留下仪器读数、离散水样分析和采水瓶的状态。给 `bottle_flags.py` 一个 WHP Exchange 瓶采 CSV，可按航次、站点和参数统计缺测、浏览原始质量旗标，再从摘要定位到某次闭瓶和原始行列。例如 I09N 航次第 2 站的 36 个瓶采盐度值中，1 个被标为可疑。它是样本 3 的 34.7133 PSS-78，在原文件第 189 行第 19 列，旗标在第 20 列。[真实导出](examples/recheck.csv)

## 从一次检查开始

运行环境为 Python 3.11 或更新版本，零第三方运行依赖。解压项目目录后运行以下命令。

```sh
python3 bottle_flags.py summary examples/i09n-start.csv --parameter SALNTY --parameter CTDSAL
python3 bottle_flags.py cells examples/i09n-start.csv --station 2 --parameter SALNTY --flag 3 > recheck.csv
python3 bottle_flags.py summary examples/i09n-start.csv --parameter OXYGEN --json > oxygen.json
./verify.sh
```

- `summary` 输出 TSV，一行对应一个航次、站、参数及单位。原旗标计数与值是否缺测独立。第 901 站的 36 个 SALNTY 单元格都是缺测、旗标 9，而同站的 CTDSAL 有 36 个仪器读数、旗标 1。JSON 还包含原输入的 SHA-256。[示例账表](examples/salinity.tsv)
- `cells` 输出逐值 CSV，保留原始精度、原单位、旗标族、解码、闭瓶身份及从 1 起算的物理行列。原字段外侧的排版空格已剥去。以 EXPOCODE、STNNBR、CASTNO、SAMPNO 唯一识别闭瓶。BTLNBR 另外记录，允许重复使用同一个瓶号。
- `--station`、`--parameter`、`--flag` 均可重复。同类条件取并集，不同类条件取交集，例如两次指定 `--flag` 可以一起导出 3 和 4。旗标解释保留在结果中，是否采用观测由分析者决定。
- 正常返回 0，结构错误、文件错误或不存在的参数返回 2，筛选后没有样本返回 3。读取完整数据段并检查字段数、重复样本身份与结束标记后才写结果。每次使用不同的输出路径保存报告。

## 读懂结果

按参数名绑定 `_FLAG_W`，以参数和单位查询 CCHDO 质量旗标表。瓶号的 3 表示漏水，离散水样的 3 表示测量可疑。仪器的 6 表示压力间隔大于 2 dbar 的插值，水样的 6 表示重复测量的均值。未知参数或单位的原始值与旗标照常导出，`family=unknown`。配对按名进行，测量列和旗标列可分开排列。

`present` 是有填报值，`missing` 是当前 Exchange 的精确缺测记号 -999，`blank` 是空字段。默认保留 -999.0 等有精度的值，因为部分参数可以真实取到这一数值。如果数据生产者确认使用以零结尾的旧式缺测记号，可加 `--legacy-fill` 将其单列为 `legacy_missing`。旗标 9、缺少旗标列和空白旗标分别保留。数值不替换或插补，接受现有旗标，科学分析仍需读航次报告。[Exchange 缺测格式](https://exchange-format.readthedocs.io/en/latest/common.html#missing-data-values)

支持 UTF-8 的 WHP Exchange BOTTLE 数据段。航次、站、采次、样本号须齐全；旗标列须有同名参数且单位为空。对 I/U 旗标体系提示不支持。该账表针对数据核对，列值的科学范围、单位换算及 CCHDO 全部提交约束请另用专用工具。

## 依据与数据许可

- CCHDO 要求提交者把一次闭瓶的参数集中到一行，建议每项测量配旗标；同一个数字在三类质量表中有不同含义。实际查阅了提交流程和 FAQ。这确定了核账所需的闭瓶身份及三类旗标。[提交流程](https://learning.cchdo.io/submitting_data/detailed_guide) [数据提交 FAQ](https://learning.cchdo.io/submitting_data/faq)
- 查阅了 WHP Exchange 的缺测、瓶采身份和质量表条款；亲测了规范中的参数、单位、质量列如何在真实航次文件内对应。保留旧式缺测口径供选择。[通用格式](https://exchange-format.readthedocs.io/en/latest/common.html) [瓶采格式](https://exchange-format.readthedocs.io/en/latest/bottle.html) [旗标表](https://exchange-format.readthedocs.io/en/v1.2.1/quality.html)
- 查阅 CCHDO 参数数据库及 NOAA/PMEL ERDDAP 的 GO-SHIP 数据元信息，核对 SALNTY、水瓶与 CTD 参数的质量约定。以数据类型分族的同时保留该 CSV 中精确行列。未运行 ERDDAP 服务或进行 NetCDF 转换。[参数注册表](https://exchange-format.readthedocs.io/en/latest/parameters.html) [PMEL 变量元信息](https://data.pmel.noaa.gov/pmel/erddap/info/cchdo_bottle/index.html)
- 航次数据来自 R/V Thomas G. Thompson 航次 325020250321（I09N，首席科学家 Viviane Menezes、副首席科学家 Leah Chomiak，2025-03-21 至 04-27）。2026-12-01 取得原文件 43067，保留其第 1–191 行和原 END_DATA。前三站的 108 行数据与原编号一致。原始文件 SHA-256 为 `e83d06c05db0aff977a26886d866cd1d097aa26312b5bf0aea2d871c9141cbb1`。CCHDO 数据政策为默认 CC0、个别提交可要求 CC BY，原文件保留调查人员与参数署名。[原始 CSV](https://cchdo.ucsd.edu/data/43067/325020250321_hy1.csv) [航次](https://cchdo.ucsd.edu/cruise/325020250321) [数据许可](https://learning.cchdo.io/policies_and_procedures/data_license)
- `parameter_flags.json` 提取自 CCHDO 2026.5.0 参数表，仅含名称、单位和旗标族。公开机器可读原表 SHA-256 为 `e464b1d8fec805c40f20adf4aa3b77e497a915f16890ba8a8b9c73a2ecd263ea`。随附 BSD-3-Clause 通知。[上游包](https://pypi.org/project/cchdo.params/2026.5.0/) [许可证](PARAMETERS-LICENSE.txt)

负责人为 P06。本地 CLI 与测试使用 Python 标准库，研发中采用原档固定列探查、测试驱动开发和完整命令复验。实施和独立评审状态见[阶段记录](STAGES.md)。

用 `python3 bottle_flags.py cross examples/i09n-start.csv --parameter SALNTY` 可看到值状态和质量旗的联合频数；同一旗标同时出现在缺测和非缺测数据时，会分成两行。每行附第一条原始观测的行号及值、旗两列的位置。[样本联合表](examples/salinity-joint.csv)
