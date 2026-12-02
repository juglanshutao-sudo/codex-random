# 16 个项目的独立交付抽查

2026-12-02 UTC，批次交付审计代理按项目说明书第 8、12、13 节核对了登记清单中的全部 16 个项目。用 `git archive` 从提交 `a607de6b034b4cbac42055a6f3bfb763cf8ef2f2` 单独提取项目目录到临时目录，按各项目 README 的入口运行。16 项全部通过所选样本，共 23 条命令，退出码均为 0。三个网页入口和十项引用资源在本机 HTTP 服务器上均返回 200。另发现三处许可措辞不清，已在文档修改后逐项复核并关闭。[登记清单](registration.json) · [项目说明书](../../../Codex_自主研发实验室_项目说明书_v3.md)

## 样本命令

每行以相应项目的归档目录为当前目录。单元格内的多条命令从上到下执行，生成物留在临时副本。P11 的最后一条用字节比较检验往返结果。

| 槽位与项目 | 实际执行的命令 | 抽查内容 |
|---|---|---|
| [P01 Arc Design](../../../arc-design--3bac--p01/README.md) | `python -B arc_design.py sample --span 60 --scenario site --trial 7` | 生成一对短弧采样记录 |
| [P02 Splice Lock](../../../splice-lock--3bac--p02/README.md) | `python3 -B splice.py trace examples/channel.json examples/deletion.json` | 使用随附信道与丢位案例运行解码轨迹 |
| [P03 Freefield](../../../freefield--3bac--p03/README.md) | `python3 freefield.py replay examples/preserve-large.csv --capacity 11` | 重放内存分配样例 |
| [P04 Paired Queue](../../../paired-queue--3bac--p04/README.md) | `python paired_queue.py run examples/quick.json quick-run`<br>`python paired_queue.py replay examples/quick.json primary 701 0` | 运行快速实验并回放指定试次 |
| [P05 Corner Census](../../../corner-census--3bac--p05/README.md) | `python3 -B census.py inspect examples/solved.txt` | 读取并检查已解魔方样例 |
| [P06 Profile Atlas](../../../profile-atlas--3bac--p06/README.md) | `python3 profile_atlas.py examples/srgb.icc` | 检查随附 sRGB 色彩配置文件 |
| [P07 Bar Loader](../../../bar-loader--3bac--p07/README.md) | `python3 -B bar_loader.py examples/chart.json` | 按训练样例生成配重计划 |
| [P08 Hunk Lamp](../../../hunk-lamp--3bac--p08/README.md) | `python3 hunk_lamp.py sample/change.patch sample/run.info` | 对补丁和 LCOV 数据生成逐行报告 |
| [P09 Postern Pulse](../../../postern-pulse--3bac--p09/README.md) | `node tests/rules.cjs` | 运行游戏规则测试 |
| [P10 Cue Quartet](../../../cue-quartet--3bac--p10/README.md) | `node tests/score.cjs`<br>`python3 tests/probe.py` | 运行舞谱模型检查和探针 |
| [P11 Merge Lexicon](../../../merge-lexicon--3bac--p11/README.md) | `python3 merge_lexicon.py train model.json examples/train.txt --merges 64 --min-count 2`<br>`python3 merge_lexicon.py inspect model.json`<br>`python3 merge_lexicon.py encode model.json examples/probe.txt > ids.json`<br>`python3 merge_lexicon.py decode model.json ids.json back.bin`<br>`cmp back.bin examples/probe.txt` | 训练模型、检查、编码、解码，输出与输入逐字节相同 |
| [P12 Fault Choir](../../../fault-choir--3bac--p12/README.md) | `python3 choir.py examples/mux.bench examples/seed.vec --pair s/0 healthy` | 在多路选择器样例上生成诊断报告 |
| [P13 Die Atelier](../../../die-atelier--3bac--p13/README.md) | `node tests/rules.test.mjs` | 运行骰子游戏规则测试 |
| [P14 Sheet Ohms](../../../sheet-ohms--3bac--p14/README.md) | `python3 sheet_ohms.py examples/asymmetric.csv` | 读取不等幅电流样例，生成方阻报告 |
| [P15 Pixel Opbook](../../../pixel-opbook--3bac--p15/README.md) | `python3 opbook.py inspect examples/workshop.qoi --pixel 68` | 定位示例 QOI 第 68 号像素的指令 |
| [P16 Wind Triangle](../../../wind-triangle--3bac--p16/README.md) | `python wind.py recover examples/tidal-leg.csv --unit kn -o leg-trace.csv`<br>`python wind.py project leg-trace.csv --frame water` | 由航段样例生成真风轨迹，再投影回风向仪 |

## 页面、路径与打包内容

- 逐个解析 16 个项目中全部 Markdown 文件的相对文件链接和图片链接，按其所在文档目录定位。182 个引用目标全部存在。抽查命令也实际从归档副本中读到了所需的随附输入。
- 在回环地址的临时端口分别提供三个静态网页，通过 HTTP 请求入口 HTML 和其中直接引用的本地脚本、样式。P09、P10、P13 分别有 5、5、3 次成功请求。本项检验浏览器入口的资源可达性。交互行为、截图与研究结论由各项目的独立审查记录覆盖。
- 检查了项目目录、源码及随附文件，未发现嵌套 Git 仓库、已纳入版本控制的 Python 缓存、依赖目录、依赖其他项目的启动步骤或硬编码的作者机器路径。工作区中 P11、P15、P16 的 Python 缓存被各自的 Git 忽略规则排除。文件名和常见凭据格式扫描未发现匹配项。
- 抽查环境为 Linux 6.18.64 x86_64、CPython 3.12.14、Node.js v24.22.3、NumPy 2.3.5、SciPy 1.17.0、Git 2.56.1。使用环境中已安装的依赖。此记录覆盖上述提交中的项目交付面，批次元数据、统一展示入口以及远端保存另行核验。

## 许可说明

| 槽位 | 发现 | 关闭依据与复核的 README Git 对象 |
|---|---|---|
| P02 | 原 README 说明标准库源码与合成材料的作者，未直接说明许可状态。 | README 明示本项目没有单独声明软件或数据许可证，并保留外部文献指引。`9835fa5f1c7d807c32d3dec3e6ca075256cfd3fd` |
| P04 | 原 README 写明“仓库许可条款适用”，但抽查提交的仓库根目录没有 `LICENSE` 或 `COPYING`。 | 原句已改为“本项目没有单独声明软件或数据许可证”。`18b5d3d3c1f1f31194a9a129bf435ec5736239dc` |
| P09 | 原 README 列出原创代码、美术和外部设计参照，未直接说明许可状态。 | README 明示该项目没有单独的软件或美术作品许可声明。`68fb85d6452d9c0f6db535c01376991e6b31bc14` |

复核也确认 P11 和 P12 的 README 已说明无单独项目许可声明。全批符合这种情况的项目共五项，为 P02、P04、P09、P11、P12。
