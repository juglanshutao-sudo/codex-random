# Field Modulus · 地磁闭合簿

给台站资料使用者的离线 IAGA-2002 核对工具。读入一段绝对场记录，逐行列出矢量模长、台站所报 F 或 G、带符号差值，以及哪些分量缺测。只依赖 Python 3.9+ 标准库。

## 运行

```sh
python3 field_modulus.py examples/kakioka.min
python3 field_modulus.py examples/controls.min --f-source independent --tolerance 1 > audit.csv
python3 field_modulus.py --help
```

首条命令对柿冈台站 2015-03-17 00:00 UTC 的三个分量求模，得 46631.781632 nT；减去台站报告的 46631.70 nT，差值为 +0.081632 nT。样例页未指明 F 的独立性，因此两条记录均显示 provenance_unknown。[样例观测](examples/kakioka.min) · [实际输出](examples/kakioka.csv) · [汇总](examples/kakioka.summary.json)

第二条命令用虚构台站检验方向、缺测及阈值。5400 角分对应正东，H=300、Z=400 时模长为 500 nT。四行依次为阈内、超限、D 缺测但模长可得、Z 未观测而无法比较。[对照输入](examples/controls.min) · [输出](examples/controls.csv)

## 解读

- 核对 Format、IAGA CODE、Reported、Data Type 与列名。支持 XYZ、DHZ、HDZ 搭配 F 或 G。排除 variation、E/V、其他布局及无绝对场依据的记录。宽松读取空白，不作全格式认证。
- X 向北、Y 向东、Z 向下。D 以角分输入，X=H cos(Dπ/10800)，Y=H sin(Dπ/10800)。Fv=√(H²+Z²)，XYZ 时 H=√(X²+Y²)。D 缺测仍可用 H、Z 求模。
- F 栏保留原始读数，difference_nt=Fv−F。只有从仪器说明确认 F 独立测量时才使用 `--f-source independent`。已知由矢量计算时指定 calculated，行标为 dependent。来源未知时仅输出数值对照。
- G 栏按台站已经报告的 Fv−Fs 解读，method=reported_g；矢量不足时 G 可编码为负标量，保留原 G 并将闭合结果标为 unavailable。
- 正的 99999 和 88888 分别表示缺测和未观测。兼容各自的重复尾数与补零，如 99999.90、88888.80。缺值保留空格和逐分量原因。
- 诊断以 |差值| 大于容差时标为 exceeds，等于时为 within。默认 1 nT 为示例筛选线，需根据台站仪器和数据处理设定。分钟均值的矢量模与标量均值可因非线性而异，小残差并非来源独立性的证据。
- 文件名可用 `-` 读取标准输入。stdout 为含原始行号的 CSV，stderr 为 JSON 行数、分类和容差。结构错误、无效数值、错误日期或 DOY 返回 2 且不给出部分 CSV。返回 0 表示报告已生成，超限记录保留在报告中。

[数据许可和三个相关工具](SOURCES.md) · [V0 独立数值试算](evidence/v0.txt)
