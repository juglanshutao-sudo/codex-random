# 批次交付报告 · 20261201-33bd978d

**完成 16/16 项。** 七类成果全部覆盖。其中 P01–P04 完成四项探索研究。P05、P06、P07、P08、P12、P15 六项有可追溯的实际工作流需求依据。16 个独立项目负责人分波开发，最高并发为 1 名总协调加 6 名子智能体。档案包含 26 份具名非作者评审和 52 个已校验的交付物 SHA-256。四项研究各有至少三位独立评审。[统一目录](../../catalog/README.md) · [立项与取舍](selection.md) · [远端回执](receipt.json)

## 从这三项开始

- **想玩一局，先试 P09 四闸旱季。** 柳埠明晚差 2 格水，远处的望坪需要三日渠程。同一清晨只能开一闸。先选村试算，再下令，到结算时回看水到底去了哪里。[启动与玩法](../../../sluice-season--33bd978d--p09/README.md) · [完整通关水账](../../../sluice-season--33bd978d--p09/evidence/solutions.json)
- **想亲手做一件成品，试 P13 宽尖字样铸坊。** 打开 Folio，保持中心线、改变笔尖角度，观察粗细笔势和字腔如何变化，再导出透明矢量字样。[工作台启动](../../../nib-foundry--33bd978d--p13/README.md) · [导出的 SVG](../../../nib-foundry--33bd978d--p13/examples/folio.svg)
- **想看一个有反例的研究，试 P03 标注交换图谱。** 在证例 A 撤掉一个中间框，看两个候选怎样同时入图；切换证例 B，观察同一交换规则为什么停在 2 个、精确解却有 3 个。[可下载图谱](../../../label-swap-atlas--33bd978d--p03/evidence/atlas.html) · [逐图分数](../../../label-swap-atlas--33bd978d--p03/evidence/scores.csv)

## 逐项结果

下表各项均已完成研发和独立复验。项目名通向独立源码目录，最后一列通向实际产物、阶段变化和署名评审。

| 槽位 · 项目源码 | 类别 | 可以做什么 | 验证结果 | 产物与记录 |
|---|---|---|---|---|
| P01 [热阻账本](../../../resistance-ledger--33bd978d--p01/) | F 工程与科研 | 按非均匀网格的半单元热阻计算界面通量，并把偏差逐面归因。 | 14 例比较四种方法。512 次平移揭示未被网格采到的薄层。 | [热流图](../../../resistance-ledger--33bd978d--p01/evidence/results.png) · [阶段](../../../resistance-ledger--33bd978d--p01/evidence/stages.md) · [评审](../../../resistance-ledger--33bd978d--p01/reviews/README.md) |
| P02 [缺测频稳谱](../../../gap-allan--33bd978d--p02/) | F 工程与科研 | 对缺测时钟记录分别采用连续窗口、前值填充和压缩时间，重算重叠 Allan 偏差。 | 128 条合成记录、21,504 个估计。在预定白频噪声块缺测条件下，连续窗口相对前值填充的平均绝对相对误差降低 12.10 个百分点。 | [误差图](../../../gap-allan--33bd978d--p02/evidence/findings.png) · [阶段](../../../gap-allan--33bd978d--p02/STAGES.md) · [评审](../../../gap-allan--33bd978d--p02/reviews/README.md) |
| P03 [标注交换图谱](../../../label-swap-atlas--33bd978d--p03/) | F 工程与科研 | 在矩形冲突图中用一个已选标注交换两个候选，并用精确解量出剩余缺口。 | 40 张拥挤图补回 34/57 个漏标。交换法保住 357 个，最小度贪心 369 个，最优解 380 个。 | [交互图谱](../../../label-swap-atlas--33bd978d--p03/evidence/atlas.html) · [阶段](../../../label-swap-atlas--33bd978d--p03/docs/stages.md) · [评审](../../../label-swap-atlas--33bd978d--p03/reviews/README.md) |
| P04 [表计字节账](../../../gauge-pack--33bd978d--p04/) | G 基础系统 | 选择整数预测器时，把每块的选择字节、尾块和残差编码一起计入文件大小。 | 16 条预定轨迹合计比最优固定基线少 11,718 字节。两条实测表计轨迹均由固定编码器胜出。 | [选择成本图](../../../gauge-pack--33bd978d--p04/evidence/selector-costs.png) · [阶段](../../../gauge-pack--33bd978d--p04/README.md#阶段) · [评审](../../../gauge-pack--33bd978d--p04/reviews/README.md) |
| P05 [纸电页码对照簿](../../../page-crosswalk--33bd978d--p05/) | C 实用软件 | 按 EPUB 目录标识和正文位置匹配纸页页标，支持罗马页码和反向定位。 | IDPF 样书 92 对页标一致。另一教材的双版本在 7 处定位到相同的后续文本。 | [双版本定位报告](../../../page-crosswalk--33bd978d--p05/evidence/v3-georgia.json) · [阶段](../../../page-crosswalk--33bd978d--p05/evidence/stages.md) · [评审](../../../page-crosswalk--33bd978d--p05/reviews/README.md) |
| P06 [译稿发布差分](../../../po-release-delta--33bd978d--p06/) | C 实用软件 | 以消息上下文、复数槽、模糊状态和 printf 参数绑定核对两版译稿。 | 总覆盖数相同的两份译稿仍检出新增漏译。实际 TeX Live 法语目录的单一变异产生 1 项新增发布阻断。 | [发布差分](../../../po-release-delta--33bd978d--p06/evidence/demo.txt) · [阶段](../../../po-release-delta--33bd978d--p06/evidence/stages.md) · [评审](../../../po-release-delta--33bd978d--p06/reviews/README.md) |
| P07 [日历例外对账](../../../ical-exception-desk--33bd978d--p07/) | C 实用软件 | 以原始重复实例 ID 跨日期匹配改期、取消、恢复与排除项。 | 真实导出和迁移演练揭示原实例的变更。已复核跨窗口双向改期、春秋换时和日历日。 | [迁移对账](../../../ical-exception-desk--33bd978d--p07/evidence/migration.json) · [阶段](../../../ical-exception-desk--33bd978d--p07/evidence/stages.md) · [评审](../../../ical-exception-desk--33bd978d--p07/reviews/README.md) |
| P08 [打印盘坐标核对](../../../tray-survey--33bd978d--p08/) | C 实用软件 | 合成 3MF 嵌套构件与实例的仿射变换，在实际盘坐标中给出越界顶点与修正平移。 | 官方六圆柱样件中两个实例各越界 2 mm，可分别定位到所属构件。 | [见证顶点报告](../../../tray-survey--33bd978d--p08/samples/wedge-report.json) · [阶段](../../../tray-survey--33bd978d--p08/evidence/iterations.md) · [评审](../../../tray-survey--33bd978d--p08/reviews/README.md) |
| P09 [四闸旱季](../../../sluice-season--33bd978d--p09/) | B 完整游戏 | 每天发出一道调水令，有限来水需提前一至三日启程，并受库塘容量限制。 | Chromium 实玩三季分别供水 17、21、22 格。2,716 个村日的试算与结算一致。 | [实玩画面](../../../sluice-season--33bd978d--p09/evidence/final/desktop.png) · [阶段](../../../sluice-season--33bd978d--p09/evidence/stages.md) · [评审](../../../sluice-season--33bd978d--p09/reviews/README.md) |
| P10 [生长版画](../../../growth-press--33bd978d--p10/) | A 视觉与交互 | 用曲线自间斥力、重采样和边界约束生成可重印的分色版画。 | 三个高密度样本的自交数从 4,271、1,127、2,943 均降至 0。可按同一配方逐阶段重印。 | [分色样张](../../../growth-press--33bd978d--p10/examples/proof.png) · [阶段](../../../growth-press--33bd978d--p10/evidence/stages.md) · [评审](../../../growth-press--33bd978d--p10/reviews/README.md) |
| P11 [迟到事件工坊](../../../watermark-works--33bd978d--p11/) | G 基础系统 | 按事件时间水位处理窗口，给迟到数据发订正；从快照继续输出。 | 2,007 个事件产生的 803 条输出与独立预言机一致，六个恢复断点均通过。 | [窗口输出](../../../watermark-works--33bd978d--p11/evidence/v0-oracle.jsonl) · [阶段](../../../watermark-works--33bd978d--p11/evidence/stages.md) · [评审](../../../watermark-works--33bd978d--p11/reviews/README.md) |
| P12 [名录对簿](../../../match-folio--33bd978d--p12/) | E AI 工作流 | 从标注对学习字段匹配似然，计算全局一对一方案，保留人工接受、驳回和重开记录。 | 3,600 个模拟候选对中找回 46/48 个真配对，有 2 个误报。可查禁用一条建议引发的全局改派。 | [人工审校记录](../../../match-folio--33bd978d--p12/evidence/sample-history.csv) · [阶段](../../../match-folio--33bd978d--p12/evidence/stages.md) · [评审](../../../match-folio--33bd978d--p12/reviews/README.md) |
| P13 [宽尖字样铸坊](../../../nib-foundry--33bd978d--p13/) | D 创作工具 | 沿笔画中心线扫掠有角度的笔尖，合成带字腔的墨迹轮廓并导出矢量校样。 | 4 倍渲染所得墨迹面积与模型相差 0.003%，裁边笔印仍保留 12 平方单位。源稿可编辑重开。 | [实际校样](../../../nib-foundry--33bd978d--p13/evidence/press-proof.png) · [阶段](../../../nib-foundry--33bd978d--p13/evidence/development.md) · [评审](../../../nib-foundry--33bd978d--p13/reviews/README.md) |
| P14 [礁盘围界](../../../reef-mosaic--33bd978d--p14/) | B 完整游戏 | 在平面图的对偶图中追踪潮池到外海的连通性，最后截断共享水路的一手可拿多池。 | 三张海图验证 144 盘合法历史。第 11 手一举得 9 分，10 比 9 的终局可重放。 | [断路回看](../../../reef-mosaic--33bd978d--p14/evidence/route-final.png) · [阶段](../../../reef-mosaic--33bd978d--p14/JOURNAL.md) · [评审](../../../reef-mosaic--33bd978d--p14/reviews/README.md) |
| P15 [录音场次切片](../../../bwf-slice--33bd978d--p15/) | C 实用软件 | 按 RIFF 分块和 cue 标记切分 BWF，平移 64 位样本时码，再拼回母带。 | 实际 BWF 切片保留样本级时码。独立验证覆盖六声道、32 位进位及母带重组。 | [切片清单](../../../bwf-slice--33bd978d--p15/examples/manifest.json) · [阶段](../../../bwf-slice--33bd978d--p15/evidence/notes.md) · [评审](../../../bwf-slice--33bd978d--p15/reviews/README.md) |
| P16 [颗粒标本音乐馆](../../../grain-museum--33bd978d--p16/) | A 视觉与交互 | 按能量和频带特征匹配原料，以跳转和重复代价选择音粒路径，再重叠合成声音。 | 三套路径均按来源谱独立重建，最大 PCM 差为 0。提供原作、最近邻与随机对照。 | [聆听成品](../../../grain-museum--33bd978d--p16/work/after-closing/mosaic.wav) · [阶段](../../../grain-museum--33bd978d--p16/evidence/iterations.md) · [评审](../../../grain-museum--33bd978d--p16/reviews/README.md) |

## 复现、审查与保存

在 Linux x86_64 上完成运行和复验，使用 Python 3.12、Node、Chromium、Playwright 与 FFmpeg。P07 的日历依赖在独立环境安装，P13 使用带 GDAL/GEOS 的系统 Python。16 套原生回归共通过 142 项测试，其中 Python 132 项、Node 10 项。[逐套运行结果](test-results.txt) 发布审计另从干净提交提取项目，运行实际入口，检查图谱交互、文件往返、归档产物和本地浏览器操作。审计指出的评审脚本临时路径已修正，11 个脚本已从无关工作目录重新执行。[发布审计与复验明细](release-audit.md)

从完整 Git 检出目录执行以下命令可复核版本、评审、哈希、目录和各项目原生回归。使用的 Python 需满足所选项目的依赖；示例中日历环境安装本批 P07 的 requirements.txt，系统解释器提供 GDAL 绑定。桌面、触屏及完整游戏操作的复现命令另见对应项目的 README。

```sh
batch=_lab/batches/20261201-33bd978d
python "$batch/verify_batch.py"
python _lab/catalog/build.py --check
python -m venv /tmp/lab-calendar-check
/tmp/lab-calendar-check/bin/python -m pip install -r ical-exception-desk--33bd978d--p07/requirements.txt
python "$batch/run_checks.py" --calendar-python /tmp/lab-calendar-check/bin/python --gdal-python /usr/bin/python3
```

**证据边界。** P01 的阈值文件首次进入 Git 晚于第一份原始结果面板；可核验分析结果是否符合阈值，Git 记录无法独立证明事前确定阈值的时间。P12 的工作流有实际依据，其识别率来自模拟留出集。P08 的越界证据来自文件几何，本批没有实物打印或物理台架测试。手机操作使用 Chromium 触屏仿真。P15、P16 验证了样本、时码、解码或重建结果，未作主观听感评价。[P01 时间线评审](../../../resistance-ledger--33bd978d--p01/reviews/P01-p03.md) · [P12 留出集](../../../match-folio--33bd978d--p12/evidence/v1-evaluation.json) · [音频量测](../../../grain-museum--33bd978d--p16/evidence/v3-measure.txt)

本批从共同登记事务 `4b1caf5` 获得序号 81–96。推送期间其他团队推进了默认分支，每次都从新的远端版本重新生成公共索引。全部作品进入默认分支的提交是 `304508e`，16 条共同登记记录在 `92eb82f` 回读为已交付。[源码整合提交](https://github.com/juglanshutao-sudo/codex-random/commit/304508e18c11e4f78d8fb3a9b36492207b9be38a) · [完成登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/92eb82fabd00f0a2fb3e99515239dbcd108e4fa8)

按批次号可在规范登记分支查归属和完成记录；从远端回执所列整合提交可重取 16 个目录，按各目录 `project.json` 的 `code_revision`、评审路径和哈希复核交付。[原始登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/4b1caf5e96305af286ffeac34a9c4a19a820f9dc) · [规范登记目录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-33bd978d) · [默认分支批次目录](https://github.com/juglanshutao-sudo/codex-random/tree/main/_lab/batches/20261201-33bd978d) · [远端回执](receipt.json)
