# 16 项公开入口的洁净导出烟测

2026-12-03 UTC，源码提交 `3c9ba2a76bbb4fc8dcb35eecaf0375a923a93c0a`。14 个命令行入口均以退出码 0 完成；两个网页服务共核对 11 个 HTTP 200 响应体。16 项目录卡所列演示文件均存在且非空。

在新建临时根目录中，用 `/tmp/batch7f/export.py` 从该提交的 Git blobs 导出 16 个完整项目。各入口都在自己的导出目录中启动，命令逐字取自本批 `cards.json`。缓存和新生成的文件仅写入临时目录。实测环境为 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、fontTools 4.61.1；P08 运行时报告 HarfBuzz 10.2.0。

**版本口径。** 下表中的 V1 是指定提交内各项目 `project.json` 的实测字段。各次命令、随附演示、后续阶段文件的精确版本均以上述提交为准。表内最后一列给出提交内目录卡演示文件的大小及 SHA-256 前 12 位，便于在洁净副本定位同一文件。

| 槽位与元数据版本 | 实跑的公开命令 | 观察到的输出或文件 | 目录卡演示及文件标志 |
|---|---|---|---|
| P01 · V1 | `python quietrail.py run --out reproduced` | 生成 3 个文件，码字、逐次 CSV 和摘要 JSON 均与随附结果逐字节相同。H1 频带变化中位数 −10.345 dB。 | [results/spectra.png](../../../quietrail--7f16ad890e--p01/results/spectra.png) · 122,685 B · `624de8242cc0` |
| P02 · V1 | `python demo.py` | 打印 4×4 负载与相关性矩阵。负载 0.80、相同副本时，未完成作业由 4,550 增至 8,320。 | [evidence/latency-grid.svg](../../../replica-queue-lab--7f16ad890e--p02/evidence/latency-grid.svg) · 11,478 B · `a7a623bbad90` |
| P03 · V1 | `python study.py analyze evidence/revised/sample.csv --seed 2026 --draws 999` | 打印 3 种估计量的上下界及区间。零件等权下界 −1.753095 μm，上界 2.393686 μm。 | [evidence/revised/coverage.png](../../../repeatability-ledger--7f16ad890e--p03/evidence/revised/coverage.png) · 122,525 B · `7cda48e7ce87` |
| P04 · V1 | `python experiment.py --out reproduced` | 生成 9 个数值文件，全部与随附结果逐字节相同。357 个候选，H1/H2 净差 0.974609/0.419922。 | [results/recovery.png](../../../night-window--7f16ad890e--p04/results/recovery.png) · 156,262 B · `429c54bb15bd` |
| P05 · V1 | `python examples/demo.py --output demo-results` | 生成 contiguous.nc（2,028 字节）与 restored.nc（1,572 字节）。验证器报 10 个变量等价，3 个站点计数为 3、0、3。 | [evidence/v3-ncas-gzip.jsonl](../../../cf-ragged-repack--7f16ad890e--p05/evidence/v3-ncas-gzip.jsonl) · 976 B · `a41a5964e315` |
| P06 · V1 | `python onix_audit.py examples/winter-offers.xml --country US --date 2016-01-02` | 美国、指定日期共有 4 条纳入、1 条待审；输出指出 9.99 与 10.99 USD 潜在重叠，并与所列证据文件逐字节相同。 | [evidence/winter.txt](../../../onix-offer-audit--7f16ad890e--p06/evidence/winter.txt) · 6,361 B · `1395d580f57b` |
| P07 · V1 | `python dep5atlas.py diff demo/source demo/before.dep5 demo/after.dep5` | 6 个路径中 2 个变更，包括新增覆盖和许可规则次序变化；输出与所列证据文件逐字节相同。 | [demo/reroll.txt](../../../dep5-atlas--7f16ad890e--p07/demo/reroll.txt) · 604 B · `cd34a4e9affc` |
| P08 · V1 | `python caret_folio.py samples/AxisProof.ttf --glyph fi --harfbuzz ltr --axis wght=650` | HarfBuzz 10.2.0，在 1,000 units/em、wght=650 下，fi 返回 360 du，与 GDEF 光标数量一致。 | [evidence/axis-650.json](../../../caret-folio--7f16ad890e--p08/evidence/axis-650.json) · 1,594 B · `e18313380a95` |
| P09 · V1 | `python -m http.server 3709 --bind 127.0.0.1` | HTTP GET 首页、engine.js、levels.js、storage.js、app.js、style.css 均为 200；6 个响应体与导出文件逐字节相同。 | [index.html](../../../annealing-room--7f16ad890e--p09/index.html) · 2,897 B · `a4057afb6fd1` |
| P10 · V1 | `python -m http.server 3710 --bind 127.0.0.1` | HTTP GET 首页、engine.js、plates.js、studio.js、style.css 均为 200；5 个响应体与导出文件逐字节相同。 | [index.html](../../../ink-basin--7f16ad890e--p10/index.html) · 4,444 B · `402408110a3b` |
| P11 · V1 | `python trace.py replay examples/equivalent.json examples/detour.steps.json` | 4 次交换全部应用，末行给出 applied=4、shown=4、verified=true。 | [evidence/v3-user-steps.txt](../../../commutation-heap--7f16ad890e--p11/evidence/v3-user-steps.txt) · 1,266 B · `062ce17d2e83` |
| P12 · V1 | `python canon.py verify demo` | 解码到 60 个 note-on、4 轨，两处锚点均零展宽。另读目录卡试听 WAV，双声道 32 kHz、88,000 帧。 | [rehearsal-A/ensemble.wav](../../../convergence-score--7f16ad890e--p12/rehearsal-A/ensemble.wav) · 352,044 B · `9d0ff869083a` |
| P13 · V1 | `python demo.py` | 六人案例穷举 15 个完美配对得到 0 个稳定解；偶环输出 A–D、B–C。标准输出与所列证据文件逐字节相同。 | [evidence/demo.txt](../../../roommate-rotations--7f16ad890e--p13/evidence/demo.txt) · 2,376 B · `7c62f993a4ee` |
| P14 · V1 | `python residue.py omit-one examples/suspect-row.json` | 原输入返回 crt_conflict；逐项排除中，移除第 3 个像（模 8，余 4）恢复认证分数 −7/11。 | [evidence/overlap-growth.txt](../../../residue-fraction--7f16ad890e--p14/evidence/overlap-growth.txt) · 990 B · `37eb14dacee9` |
| P15 · V1 | `python spool.py verify examples/quay.json evidence/v1/quay.plan.json` | 返回 valid=true，从 Depot 闭合；覆盖 5 条边、走 7 步，成本为 11+4=15。 | [evidence/v1/quay.plan.json](../../../route-spool--7f16ad890e--p15/evidence/v1/quay.plan.json) · 1,283 B · `4da0785a0aab` |
| P16 · V1 | `python spine.py read examples/wing-score.json` | 输出 Soundings 及 7 行错位诗，依次读取行内大写字母得到 LANTERN。 | [examples/wing-proof.txt](../../../spine-compositor--7f16ad890e--p16/examples/wing-proof.txt) · 1,512 B · `6f0aa0558c7a` |

P09 与 P10 的 HTTP 服务均绑定到 127.0.0.1。默认沙箱首次拒绝创建套接字后，使用本机网络权限原端口重试，取得上述响应后关闭服务。此次浏览器入口覆盖页面、脚本和样式文件的交付；游戏操作、图片编辑和回放交互由专项评审记录。

此表记录打包技师从目录卡执行入口后的实际观察。独立评审材料另见[本批评审目录](reviews/)。
