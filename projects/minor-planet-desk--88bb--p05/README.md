# Minor Planet Desk · 小行星观测夜报

把一批 MPC1992 的 80 列光学测量归算成可排序的 UTC、赤经和赤纬，按天体及台站检查相邻观测的角距离、时间间隔和视运动。每个结果可以回到原文件的物理行。随附案例来自 2024 YR4 的发现通报，含五个台站的 17 次实际测量。

## 运行

需要 Python 3.10 或更新版本，核心工具只用标准库。进入本目录执行下列命令，选择一个尚未存在的报告目录。

```sh
python desk.py samples/yr4.obs80 my-night
python -B verify.py
```

W68 台站标有发现星号的第 5 行跨过相邻字段之间的空格，保留了六位小数日。解码结果为 `2024-12-27T05:42:49.507200Z`、赤经 `134.1707000000°`、赤纬 `−0.2699805556°`。四次 W68 测量累计经过 1199.463220 角秒，跨度 3160.080000 秒。[已生成的轨迹表](evidence/yr4/tracks.csv)

| 输出 | 如何读 |
| --- | --- |
| [observations.csv](evidence/yr4/observations.csv) | 原顺序、行号、两个原始天体代号、台站、标志、UTC、J2000 度数、星等与波段、原始 80 字节文本和轨迹编号 |
| [tracks.csv](evidence/yr4/tracks.csv) | 每个分组的历元数、重复位置和冲突历元数、首尾时间、累积角距离及平均角速度 |
| [intervals.csv](evidence/yr4/intervals.csv) | 每对相邻时间的起止行号、间隔、球面角距离和角速度；用于找到突跳或不同台站的取样差异 |
| [rejected.csv](evidence/yr4/rejected.csv) | 行号、失败字段或字节宽度、可读内容、可恢复原始行内容的十六进制字节 |
| [manifest.json](evidence/yr4/manifest.json) | 输入 SHA-256、行数、各台站计数、间隔阈值和识别出的上下文头行 |

退出码 0 表示有观测并且全部通过。1 表示生成了报告，含拒收行或没有有效观测。2 表示 I/O 或命令错误。已有输出目录会受到保护，每次运行完整写入一个新目录。程序读取单一输入并保留所有原始观测。可用 `--gap-hours 4` 调整分组时限。

## 归算约定

- 第 16–32 列的小数日按每天 86400 秒换算为微秒。第 33–44 列为时分秒，转为度数须乘 15。第 45–56 列的符号作用于整个角度，包括 `-00`。导出保留十位小数，原文件的测量精度仍由原始字段给出。
- 以永久编号优先、其次原样使用暂定代号，再以三字符台站分组。默认相邻时刻超过 8 小时开始新的轨迹，跨 UTC 午夜可以继续。不同别名的关联需要已知星历或身份表。这里的分组时限是本地夜报规则。
- 使用 J2000 方向的球面大圆夹角，路径长度按历元顺序逐段求和。相同时间及坐标只贡献一次位置；两极具有相同赤纬的所有赤经表示同一方向。相同时间出现多个方向时，保留全部观测并标记冲突。相邻冲突端点的速率及整条轨迹的汇总速率留空，其他可计算的区间继续导出。
- 支持可打印 ASCII 的常规单行、完整时分秒及度分秒光学记录，台站码检查字符形式。历史精简坐标、漫游台站、雷达、卫星双行记录和其他未支持模式进入拒收表。支持普通 CCD、CMOS、摄影及部分公开档案光学标志，具体集合见 `OPTICAL`。已知报文头会留在 manifest。特殊闰秒的历时修正、台站码注册核验、提交认证和轨道拟合超出本工具的归算范围。轨迹速度只描述相邻观测间的视运动。
- 处理空间随观测行数增长，排序随各组规模增长。本工具面向单次夜报；全档案流式索引属于另一种工作负载。

## 为什么做这个工具

MPC 的报送文档要求保持固定列和纯文本。Project Pluto 在导入 Find_Orb 的说明中把列错位列为常见问题，并展示如何按时间整理多台站观测。MPC 官方转换教程展示了把 `obs80` 拆为时间、角度和台站的工作流，也指出该格式缺少测量误差字段。我们据此推断，能在同一份夜报里追到原行的拒收表和逐段速率，便于观测人员定位录入异常。未开展用户访谈。[MPC 报送流程](https://docs.minorplanetcenter.net/mpc-ops-docs/astrometry/reporting-observations/) · [Find_Orb 导入指南](https://www.projectpluto.com/fo_help.htm) · [MPC 转换教程](https://docs.minorplanetcenter.net/tutorials/notebooks/mpc_tutorial_ades_conversion/)

三个参照各有不同的检查目标。MPC1992 标准决定了字节位置、单位和符号；官方 IAU-ADES 工具链提供后续标准格式和提交校验；Find_Orb 接受多台站观测并用于轨道计算。实际查阅三者文档，并以 Astropy 7.2.0 对本案例的各条角度和各段距离作独立数值比较。本工具提供可审计的夜报 CSV，其承诺范围止于观测归算。[MPC1992 格式](https://docs.minorplanetcenter.net/mpc-ops-docs/observations/mpc1992-format/) · [IAU-ADES 项目](https://github.com/IAU-ADES/ADES-Master) · [Find_Orb](https://www.projectpluto.com/find_orb.htm)

## 样本与验证

`samples/yr4.obs80` 为 2024 年 12 月 27 日 MPC 发现通报的全部 17 条观测记录。观测归属以通报的 Observer details 为准。数据从发布方页面逐行提取，保留原始字段及顺序，以 LF 结尾。源数据 SHA-256 为 `ede2f8edc15ab6a9da4a71a10ac224936dca1a9dd2e355300c76335cbf11639f`。这里重现科学测量值，样本的来源声明独立于原创程序。[MPEC 2024-Y140 原始通报](https://minorplanetcenter.net/mpec/K24/K24YE0.html)

批次 20261201-88bbedb1，P05，负责人 /root/p05。优先突破了满宽相邻字段的解析、赤纬负零、跨日、跨赤经零点和质量冲突的可追溯性。测试须通过实测数据、畸形输入与球极重复记录，重新打开所有 CSV 验证字段与行号。数值复验与阶段记录见附录。[研发与复核](evidence/validation.md)
