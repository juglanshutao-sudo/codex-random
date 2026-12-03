# P08 · 最终独立复验

独立复验 /root/review_practice，2026-12-03 UTC。最终提交 `9d6872e59f53c6e50d7563939e4ab05898e9f5e5`，Git 树 `95fc07b5c9ea65a8b6cccd868961ba64a3d2c440`。Linux 6.18.64 x86_64，Python 3.12.14。将逐文件核对过 Git blob 的版本复制到独立临时目录；通过 CLI 运行，再用 Python 标准库重新打开交付物。本文命令从项目目录运行。

## 原下降案例及公开越界例

沿用初评的站 001 水位、两版源表和时间安排。两表水位均为 0、2、4；旧表流量 0、4、8，新表流量 0、2、6。新安排 02:00 生效，05:00 同一表号另起生效期。七条乱序观测 (小时,水位) 为 (06,5)、(05,4)、(03,4)、(02,3)、(01,3)、(07,空)、(08,0)。日期均 2000-01-01 UTC，水位单位 m、流量单位 m³/s，基准 local。

```sh
python -B gauge.py --station 001 --timeline timeline.csv --observations obs.csv --cadence-minutes 60 --start 2000-01-01T00:00:00Z --until 2000-01-01T10:00:00Z --case-id QA-001 --reason 'local review' --out orig08
```

终端实得 `Peak magnitude 2 m3/s at 2000-01-01T02:00:00Z | signed change (new minus old) -2 m3/s`；summary.json 同时保存 magnitude_q=2 和 delta_q=−2。3 笔变化、2 段、2 笔不可比较。另通过 README 同一界面运行 examples/field-check。USGS 测次 320 的水位 4 ft，输出两侧均为有效域 0.5–0.62、above、outside，流量空白；源表号、路径、行号均在 CSV。初评关于峰值表述与越界诊断的两项通过。[USGS ADAPS §6.4.4–5](https://pubs.usgs.gov/of/2003/ofr03123/6.4rdb_format.pdf#page=4)

## 交接、采样缺口和等幅反号

重开 orig08/impact.md，案例号 QA-001 及链接均正确；逐一打开 samples.csv、affected.csv、coverage.csv、gaps.csv、summary.json。10 个应到时间戳里 7 个实到、缺 3 个，三个缺行时间 00、04、09 分属三个交接段。06 时的源文件第 2 行水位高于有效域上限；07 空水位仍计为实到。两者均与缺行分别入账。

为避免只验证同方向峰值，再将新表的三个格点流量改为 2、2、10；旧表和生效安排不变。用 (04:00,4)、(02:30,1)、(02:00,2)、(05:00,4) 替换观测，再运行相同时间窗。逐格手算 02:00 差 −2，04:00、05:00 均 +2，02:30 两版均为 2。读回结果仍选 02:00 的有符号 −2，幅值 2；10 个名义时间戳中 3 个实到、7 个缺失，另有 1 个偏离网格的实到，后者参与流量比较。04:00 与 05:00 虽然连续且沿用表号，但处于不同生效期，affected.csv 正确拆段。作者套件 `python -B -m unittest discover -s tests` 实跑 22/22 通过。本次复验覆盖下降、正负并列、格外到样、空水位和责任交接。
