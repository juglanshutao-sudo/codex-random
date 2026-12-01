# P06 · 气象日值核账簿（ghcn-dayledger）

面向取用 NOAA 单站原始固定宽度数据的水文、气候分析人员。一个 .dly 月记录的 31 个槽并不总是 31 个观察日。分别识别实际日期、缺测哨兵和带质量标志的记录，可回答某月有多少天参与计算，以及哪一天的原始数据被排除、为什么。产出按台站×月×要素分组的核账表，另可导出含三个原始标志和字节列的逐日账，离线运行。

## 需求与参照

- NCEI 说明 GHCNd 服务于重降水天数、热浪持续时间等逐日分析，站点数据会补订、质量标记也可能随订正改变。下游需要把实际使用的原始值、覆盖率与输入版本一起保留。[NOAA 数据产品](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily) [原始数据论文](https://doi.org/10.1175/JTECH-D-11-00103.1)
- Copernicus 的实际资料制作流程区分通过质控、未通过和缺测等状态。Durre 等在全球台站数据中检出了大量可疑观察；这一发现支持单列“有数值但质控失败”的记录。程序沿用数据提供者的筛查结果。[Copernicus 用户指南](https://confluence.ecmwf.int/spaces/CKB/pages/576392638/) [Durre et al. 2010](https://doi.org/10.1175/2010JAMC2375.1)
- NOAA .dly 格式表确定 21 列记录头、31×8 列日记录、三旗标位置和 -9999 的含义。借鉴其逐列编号，导出 1 起始、含端点的源列，核对人可直接用文本工具复检。国内外记录源头各异，MFLAG 值 P 是来源系统的“缺测推定为零”，T 是微量，必须各自保留。[NOAA 原始格式](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)
- VFS::read.dly 支持仿真前转换降水至毫米、温度至摄氏度并保留每个要素的 flags，示例展示月均最高温。借鉴单位转换，保留原始整数；月均/合计显式注明参与计算的天数和单位。[VFS 文档](https://search.r-project.org/CRAN/refmans/VFS/html/read.dly.html)
- rOpenSci 的 rnoaa 支持从本地单站 .dly 文件读取、再按要素拆解。借鉴这种离线复现路径，额外支持质量剔除追溯、单站月份筛选和逐日导出。[rnoaa ghcnd](https://docs.ropensci.org/rnoaa/reference/ghcnd.html)

## 已做的可行性探查

从 NOAA 获取 Phoenix Airport（USW00023183）原档前 32,448 字节。查询时版本为 3.35-upd-2026112818。原始第 34 行是 1934 年 2 月 TMIN，实际 28 天、1 个 I 标志、27 个空质量标志；第 60 行是同年 8 月 TOBS，3 个缺测、2 个 O、1 个 I。原始第 114 行是 1938 年 2 月 PRCP，前三天依次为 0(P)、43、0(T)。样书用这些真实记录，单列数据来源、取样范围和 SHA-256。预研原始字节在 /tmp/lab-p06-noaa.dly，最后不完整行勿纳入。[站点原档](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00023183.dly) [NOAA 版本](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-version.txt)

## 拟交付与验收

- CLI 对本地原始数据核账，能按台站、月、要素选择；人读月表、机器可读 JSON 和逐日 CSV 可保存再读。每行显示可用／缺测／有值但带 QFLAG 的天数，三者相加等于公历当月天数。未出现的整条记录不合成天气数据，筛选无匹配给出提示。
- 闰年二月计 29 日、平年计 28 日；31 个固定槽中超出公历的槽必须为空哨兵，非空时给出可溯源输入错误。检查坏月、截断／超长行、值字段、重复台站×月×要素，不悄悄接受错位数据。
- 带 MFLAG/T 或 P 的可用降水原样保存，零不当成缺测，默认也不为微量指定正值。只把非空 QFLAG 的非缺测值排除。普通降水合计在月不完整时标成可用日合计。月均极温只基于可用日。未知要素保留原始整数与 flags，避免猜测单位或统计公式。
- 端到端用上面的真实日值逐项验证，再用合成边界验证闰日、月末填充、行宽、冲突、全缺测、异常选择。演示提供有效命令与可重算输出。分析边界为输入覆盖的局地观测，未实施均一化、插补或区域气候推断。

独立备选沿用“邮票库存配资费”。以用户指定面额、数量和每封信目标资费求受限整数分配，用枚举验证最优解；研究与项目验收可独立开展。[USPS 寄信指南](https://www.usps.com/ship/letters.htm)
