# Decade Strip · 图森树轮逐年档案

把 Tucson 固定列宽环宽文件拆成可编辑的逐年 CSV。每个测量值都带原行、原列和该树芯的测量步长。修改后可写回十年行，再用编辑表逐年核对发布文件。适合在档案交接前复查单位、缺年、零宽和编辑差异。

## 跑一次实际交接

在本目录执行，使用 Python 3.10 以上版本的标准库。Linux / Python 3.12.14 已实测。下面的临时工作区可重复创建。

```sh
work=$(mktemp -d)
python3 decade_strip.py unpack samples/TP_BELE.rwl "$work/bele"
python3 decade_strip.py pack "$work/bele" "$work/rebuilt.rwl"
python3 decade_strip.py verify "$work/bele" "$work/rebuilt.rwl"
head -n 3 "$work/bele/observations.csv"
```

```text
unpacked 2 series, 164 annual rows, 0 missing
pack: 2 series, 164 annual rows verified
verify: 2 series, 164 annual rows verified
series,year,status,width_mm,step_mm,source_line,source_column,source_token
TP2058e,1933,observed,1.796,0.001,1,13,1796
TP2058e,1934,observed,1.602,0.001,1,19,1602
```

保留整个工作目录。其中 `source.rwl` 是输入原件，`archive.json` 记录原件 SHA-256、保留的头行以及各芯的终止码位置。用文本编辑器或电子表格打开 `observations.csv`，系列编号按文本导入。常规修订改 `status` 和 `width_mm`，保留原始定位。缺测写 `missing` 并清空毫米值，真实零宽写 `observed,0`。每一系列在表内的首尾之间须逐年连续。输出使用新文件名。若表含半个测量步长、保留值冲突或重复年份，CLI 返回 2，错误会指出原因。原始列描述导入时的证据，新导出如需新的定位，再次运行 `unpack`。

例如要演示修订，可改**合成样本**的第一年并复查旧文件差异。该命令保留实测样本原值。

```sh
python3 decade_strip.py unpack samples/edge-synthetic.rwl "$work/practice"
sed -i 's/observed,0.17,/observed,0.24,/' "$work/practice/observations.csv"
python3 decade_strip.py pack "$work/practice" "$work/revised.rwl"
python3 decade_strip.py verify "$work/practice" "$work/revised.rwl"
python3 decade_strip.py verify "$work/practice" samples/edge-synthetic.rwl
```

最后一条预期报告 `error: C01 1997: CSV ticks=24, RWL ticks=17`，退出码 2。若文件有三行已知站点头，在解包命令末加 `--header-lines 3`。保留的头行在导出时原样排列，换行统一为 LF。若编辑会改变站点头记录的年份范围，需在发布前人工核对这些文本。

## 格式约定与判读

- 支持固定 8 列系列名、4 列行首年份、每个值 6 列。四列可表达的年份为 −999 至 9999，按文件的整数年编号连续计数。承办人需确认数据是环宽，当前工具处理单位为毫米的测量记录。
- 每系列末字段 `999` 指 0.01 mm，`-9999` 指 0.001 mm。可混合两种精度。较细精度中的 999 为 0.999 mm。较粗精度中的内部 999 同时可能是误置的终止码或实测 9.99 mm，工具给出行列并要求核查原始记录。较粗精度末尾的 999 按标准解释为终止；若生产软件遗漏了终止码且恰以 999 实测收尾，仅凭字节无法判别。
- 首行从写明年份起算。跨行的缺年逐年标为 `(gap)`，定位到恢复记录行，列留空。两个有效字段间的空槽记为 `(blank)`。负数缺测码保留原值，`-9999` 保留给终止。零宽保持为观测。解码时行尾空格为填充；文件末尾仅凭空格无法推断未知年份。
- 重新编码时缺测统一输出 `-999`，保留年度观测状态和精度。文件字节、负数缺测码方言和原始空白可在 `source.rwl` 回查。输出按自然十年分行，最后一个完整十年后的终止可自占下一行。保留 9999 年时终止码附在末行。
- V1 对宽松分隔、站点尾缀、五列远古年份、重复或交错系列、无终止文件将报告异常；对已知头行采用显式计数。每个包只编辑既有系列与单位。档案来源和合成边界详见[数据出处](samples/SOURCES.md)。

## 依据与检验

NOAA 的列布局和终止规则决定本项目的读写契约。dplR 处理更多历史方言，本项目把原始行列和每次改表后的可复核性放在前面。Tellervo 的 TRiCYCLE 可交换多类格式，本项目针对 Tucson 单一格式的年度账表。ADS 的归档指南强调原测量与元数据都要保留，本项目随包附原件和头行，完整 TRiDaS 元数据仍需所属档案系统保存。这些是公开工作流依据；本项目未开展用户访谈。[NOAA 格式 §III](https://www.ncei.noaa.gov/pub/data/paleo/treering/treeinfo.txt) · [dplR 读入规则](https://rdrr.io/cran/dplR/man/read.tucson.html) · [Tellervo 手册附录 U](https://tellervo.org/assets/tellervo-manual.pdf) · [ADS 归档 §§3.1–3.5](https://guides.archaeologydataservice.ac.uk/dendro/archiving/)

```sh
python3 docs/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

负责人为批次 P07。源码采用 MIT，HF407 数据采用 CC0，NOAA 样例另列来源。命令入口在 `decade_strip.py`，实测及合成输入在 `samples/`，保存的运行产物在 `artifacts/`。迭代目标、真实结果与余项见[版本记录](docs/iterations.md)。

已有年度的三列来源必须与原件逐字对应。新增首尾年份时，source_line 和 source_column 留空，source_token 填入 `(new)`。错改来源会指出 CSV 行、年份及第一个不一致的字段。八字符系列名以连字符结尾、年份为三位或更短时，可按现有列宽完整往返。连续形如 `-1200` 的第 8–12 列可能表示五列年份，默认报告歧义。

## 五列古年份的档案

CA667 的第一支芯 SS004B 在第 8–12 列写有 −2649 等年份。对这一明确的来源使用以下命令。新工作包会保存选定方言，pack 与 verify 会使用同一解释。若有档号 FOREST1-、四位正年份 1980，则选择 `--year-layout four`；默认 strict 会指出这类字节布局的歧义。bce 模式允许最多七个字符的档号携带 −9999 至 −1000 的年份，普通行仍可用八字符档号。按资料自身的整数年份计数。站点头包含全站时间范围，示例仅含其中一支芯。

```sh
python3 decade_strip.py unpack samples/CA667-SS004B.rwl "$work/bce" --header-lines 3 --year-layout bce
python3 docs/bce_check.py
```

[独立按原始字段重新计数的程序](docs/bce_check.py) · [196 个年度结果的往返复验](artifacts/v3-bce.txt)
