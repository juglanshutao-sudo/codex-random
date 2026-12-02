# 时间拼缝 · CF Seams

把同一科学序列的 NetCDF 切片交给命令行，先核对时间，再决定如何拼接。报告以文件路径和从 0 开始的原始行号标识记录。它同时保存文件中的原始数值、时间单位、参考原点、日历，以及换算后的日期和区间。对可确定的时间顺序可直接依行提取数据；出现嵌套重叠、空档或歧义时，可从报告回到相应源行。

本项目为批次 20261202-52f415bb 的 P07，负责人为 /root/p07，目录为 cf-seams--52f415bb--p07。主要使用者是准备归并重复交付、独立命名或分年保存的气候数据的人员。使用者先选定同一变量、成员、网格和采样位置对应的时间切片。如果将来自不同实验的记录放在一起，工具只能描述它们的时间关系。

## 五分钟复现

使用 Python 3.10 或以上。已测试 Python 3.12.14、netCDF4 1.7.3、cftime 1.6.5 和 NumPy 2.3.5。新环境首次安装依赖后可离线运行，演示所用的五个 NetCDF 文件已随项目提供。

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python cf_seams.py --step-seconds 21600 --json air.json examples/air-south.nc examples/air-north.nc
.venv/bin/python -c "import json; print(json.load(open('air.json'))['safe_order'])"
```

两个切片取自相同 NOAA 网格点的连续八次六小时记录。终端会给出 north 的第 0–3 行，然后是 south 的第 0–3 行。JSON 中的顺序能复原 2013-01-01 00:00 至 2013-01-02 18:00 的数据，前后相隔 42 小时。完整示例见 [已重开的报告](evidence/air-order.json)。

```bash
.venv/bin/python cf_seams.py --json overlap.json examples/blue.nc examples/inset.nc examples/red.nc
```

第二个命令预期返回 1。blue.nc 的单位为天，red.nc 和 inset.nc 使用小时。red 的第 1 行和 inset 的第 0 行在 2001-01-02 03:00–05:00 同时覆盖；red 和 blue 在次日零点共用端点，各自仍只覆盖相邻的一侧。核实 inset 是误选切片后，移除该输入，保留 blue 和 red 重跑即可得到三行顺序。见 [重叠现场的完整报告](evidence/nested.json)。

## 判读结果

| 退出码 | 状态 | 后续操作 |
| --- | --- | --- |
| 0 | ordered | 采用 safe_order 指示的行顺序。无 bounds 的记录只能证明采样时刻的顺序。 |
| 1 | inspect | 查看重叠的全部来源、空档两侧的邻接行、重复中心、点间距异常或跨历法/边界混用。分别检查相关切片后重跑。 |
| 2 | invalid | 检查具体文件的缺字段、缺失值、轴方向、边界或日历。其余可解析文件的逐组证据仍会保存；命令行参数或报告路径错误则从终端读取诊断。 |

支持 `--time 名称` 选择根组中的一维时间变量，默认读取 time。指定 `--json 路径` 后，临时文件在目标目录写入完整报告，再替换目标。源切片以只读模式打开。输出禁止指向输入路径。命令行列出发生问题的时间段，JSON 保留单源覆盖段、所有原始值和逐行拼接方案。

- 在同一受支持日历内，解析各文件的单位、UTC 数字偏移和原点。比较时刻使用整数微秒，四舍六入、正中取偶。报告的 raw 和 raw_bounds 为存储域数值，解码时使用 netCDF4 对缩放、偏移与缺失属性的处理。两个相差不足一微秒的时刻可能被量化到同一点。
- 对物理边界，以从小到大的端点扫描活动行集合。遇到公共端点先结束旧单元，再开始新单元，逐段记录所有来源。空档指给定有界切片内部从最早边界到最晚边界之间没有覆盖的部分。缺少外部预期起止时，首尾文件之外的覆盖无法判断。
- 对无 bounds 的点数据，逐对记录相邻不同采样时刻的真实间距。指定固定的 `--step-seconds` 才会标出违反约定的间距；为步长整数倍时还给出间隔中缺失的格点数。显式步长只作用于点记录。变长自然月采样不应设置固定秒数。混合点数据与有界数据时会给出 mixed_bounds，覆盖段只代表有边界的行。
- 每个文件的代表时间须单调，倒序允许。中心相同的行合组展示；拒绝把不同日历族强行拼成一条轴。支持 standard/gregorian、proleptic_gregorian、julian、360_day、noleap/365_day、all_leap/366_day。采用 cftime 民用历与每日 86,400 秒约定，支持公元 1–9999 年、微秒至日的指定单位。闰秒时间标尺、climatology、显式自定义月份、零宽单元和多维时间坐标需另行解释。未实现网格、变量含义、单位或数据载荷的一致性验证。

## 难点、参照及实际差距

真实需求来自 Pangeo 的 Daymet 年度 NetCDF 到 Zarr 迁移讨论。操作者介绍了年度追加、多个变量与坐标的实际组织，并确认早期方案曾放弃处理时间编码。讨论中“不同基准日却具有相同数值”的例子用于说明风险。瑞典 NSC 的 ESGF 发布前自动验收则展示了 nctime 对 4,960 个文件、62 个数据集执行时间检查。尚未开展使用者计时或访谈。[Pangeo 工作记录](https://discourse.pangeo.io/t/netcdf-to-zarr-best-practices/1119) · [NSC 验收日志](https://nsc.liu.se/ESGF/2020-12-28-Containerized_nctime_for_time-axis_checks_of_CMIP6_data/)

| 已查看的参照 | 参照能力及本版实测范围 |
| --- | --- |
| nctime 文档与 overlap 源码 | nctime 在 CMIP 发布中处理文件周期、完整及部分重叠，也能结合发布约定修正数据。本版用任意文件名、逐行实际边界找出嵌入另一个单元的两小时来源。未运行 nctime，可比较的是公开的机制与输出约定。[操作文档](https://espri-mod.github.io/nctime/nctcck.html) · [文件范围源码](https://raw.githubusercontent.com/ESPRI-Mod/nctime/master/nctime/overlap/handler.py) |
| xarray 的文档与 combine_by_coords 实际执行 | 对 NOAA 两个切片的 8 个日期和温度进行独立对照，顺序和值均一致。两文件全局 history 记录不同，运行对照时选择 drop_conflicts。CF Seams 汇报时间来源；xarray 能够拼接整个多维数组并检查其他属性。[xarray 合并契约](https://docs.xarray.dev/en/stable/generated/xarray.combine_by_coords.html) |
| CEDA time-checks 仓库与运行说明 | 其文件名、单文件增量和月中时间检查可用于规范化目录。本版验证任意命名切片的实际坐标，提供固定步长选项；未实现 CEDA 的 CMIP 文件名频率规则。[CEDA time-checks](https://github.com/cedadev/time-checks) |
| CF 1.13 的时间坐标及一维界限约定 | 以边界和坐标的方向、中心落在单元内及公共端点为验收。CF 的其他时间标尺、气候态及完整语言范围超出当前支持集。[CF 第 4.4 和 7.1.1 节](https://cfconventions.org/cf-conventions/release/v1.13.0/cf-conventions.html) |

## 验证与证据

```bash
.venv/bin/python v0.py
.venv/bin/python test_seams.py
.venv/bin/python verify.py
# 可选的 xarray 基线
.venv/bin/python -m pip install xarray==2025.12.0
.venv/bin/python verify.py --xarray
```

| 阶段 | 目标、实现与观察 |
| --- | --- |
| V0 | 临时技术验证推广为 v0.py。按三份真实序列化切片的每一对边界求交，覆核文件原点和小时／天换算。三个接触点／段中，两次只相接，一次具有正时长。该逐对验算适合小样，未提供多重覆盖报告。[原始输出](evidence/v0.txt) |
| V1 | CLI 新增日历归一化、逐行证据、区间扫描、点步长、反向轴、坏文件恢复和原子保存。12 项端到端测试覆盖嵌套、跨历法、无 bounds、时区拼写、非整数秒、坏边界及覆盖源文件保护。100 个固定种子的多文件小样共 1,214 个小时格，与逐格中点穷举一致。真实后端读取跟踪只观察到 time 与 edges 的数组访问。[测试输出](evidence/v1-tests.txt) · [逐格基线和真实数据复读](evidence/v1.txt) |

完整上游文件含 2,920 次六小时采样。作者已实跑并确认 2013 年初至 2014 年末的顺序；两份小切片随工程分发，可离线复现逐行报告。要复现完整上游检验，可按来源说明下载同一 SHA-256 的原件，再运行 `verify.py --xarray --full-air 原件.nc`。报告保留所有样点及覆盖段，极端高重叠输入的证据大小会随每段来源数增长。未将本次小批验证外推为生产级吞吐或科学变量的完整合并许可。

## 数据、代码与许可

原创程序、测试及三个构造切片按 [MIT 许可](LICENSE) 使用。air-north.nc 和 air-south.nc 是从 NCEP/NCAR Reanalysis 1 教学镜像抽取的片段，均来自 75°N、200°E；north 和 south 只是文件名。两份输出分别含源时间维的 [0,4) 和 [4,8) 行，保留原始时间、温度编码及单位。数据由美国科罗拉多州博尔德的 NOAA/OAR/PSL 提供。本项目制作了提取件，提取件并非 NOAA 发布物。上游数据与使用条件见 [xarray 教学镜像](https://github.com/pydata/xarray-data/blob/master/air_temperature.nc) · [NOAA 数据页](https://psl.noaa.gov/data/gridded/data.ncep.reanalysis.html) · [NOAA 使用声明](https://psl.noaa.gov/disclaimer/)。

```bash
curl -fL https://raw.githubusercontent.com/pydata/xarray-data/master/air_temperature.nc -o air_temperature.nc
.venv/bin/python specimens.py --air-source air_temperature.nc
.venv/bin/python verify.py --xarray --full-air air_temperature.nc
```

提取脚本核对整份源文件的 SHA-256 为 c606b89c35970a2983b914b76df4adbb409003ef34aa7cfd7f582e41f307482b 后才生成数据片段。运行时依赖按其各自许可证分发。[netCDF4-python](https://github.com/Unidata/netcdf4-python) · [cftime](https://github.com/Unidata/cftime) · [NumPy](https://numpy.org/)

### 重叠与缺口各占多久

V2 在加上原点之后统一按微秒取偶舍入，两种历元表达同一半微秒时得到相同中心和区间边界。V3 在有 bounds 的每个历法组内汇总最早至最晚边界之间按覆盖来源数分类的时长，单位为整数微秒。三份记录重叠一分钟时，overlap_us 计一分钟，redundant_row_us 计两分钟。union_us 与 gap_us 之和等于 envelope_us。纯采样点不推断持续时间。[跨原点复验](evidence/v2-cross-origin.txt) · [三重覆盖及原流程测试](evidence/v3-tests.txt)

[独立验收与修正复验](reviews/acceptance.md)
