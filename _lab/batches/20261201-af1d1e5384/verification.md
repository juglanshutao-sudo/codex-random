# 冻结源码验收

以下命令由主智能体分别从各项目的 Git 归档解包到空目录后执行。测试框架计数的 141 项 Python / Node 检查全部通过。另执行钟表游戏的全配置断言脚本，三个界面项目均在真实 Chromium 里完成浏览器流程。表中的提交可下载相同版本的源码和样例。运行环境为 Linux x86-64、Python 3.12.14、Node 和 Chromium。音频数值复跑使用单线程 OpenBLAS。

| 项目 | 被测提交 | 在项目目录执行 | 结果 |
|---|---|---|---|
| [P01 Crossing Drift](../../../crossing-drift--af1d--p01/README.md) | [70b51edc](https://github.com/juglanshutao-sudo/codex-random/commit/70b51edc3b5d1c66cb709cdee38b5f367f6d86de) | `python3 -B -m unittest discover -v` | 8 项通过 |
| [P02 Shard Census](../../../shard-census--af1d--p02/README.md) | [7f2e761c](https://github.com/juglanshutao-sudo/codex-random/commit/7f2e761ceb5c4374f61ff414f0aac592e75176e4) | `python3 -B -m unittest discover -v` | 10 项通过 |
| [P03 Horner Witness](../../../horner-witness--af1d--p03/README.md) | [7f2e761c](https://github.com/juglanshutao-sudo/codex-random/commit/7f2e761ceb5c4374f61ff414f0aac592e75176e4) | `python3 -B -m unittest discover -v` | 7 项通过 |
| [P04 Interface Ledger](../../../interface-ledger--af1d--p04/README.md) | [f97f40de](https://github.com/juglanshutao-sudo/codex-random/commit/f97f40de8c05a73b9cde8e08995e8050300a6657) | `python3 -B -m unittest discover -v` | 10 项通过 |
| [P05 Berger Desk](../../../berger-desk--af1d--p05/README.md) | [6f4bc897](https://github.com/juglanshutao-sudo/codex-random/commit/6f4bc897c7a36286d7faf09d55aa5dda948ceedd) | `python3 -B -m unittest discover -v -s tests` | 9 项通过 |
| [P06 Night Submission](../../../night-submission--af1d--p06/README.md) | [6f4bc897](https://github.com/juglanshutao-sudo/codex-random/commit/6f4bc897c7a36286d7faf09d55aa5dda948ceedd) | `python3 -B -m unittest discover -v` | 10 项通过 |
| [P07 Term Ferry](../../../term-ferry--af1d--p07/README.md) | [3e73dbe8](https://github.com/juglanshutao-sudo/codex-random/commit/3e73dbe872bcb79cdcc14fd77c6c2664d1fa3328) | `python3 -B -m unittest discover -v -s tests` | 12 项通过 |
| [P08 Ladder Fit](../../../ladder-fit--af1d--p08/README.md) | [cda62937](https://github.com/juglanshutao-sudo/codex-random/commit/cda6293789fb228aec9f719d10c31dd3ec3c7754) | `python3 -B -m unittest discover -v -s tests` | 9 项通过 |
| [P09 Twist Domino](../../../twist-domino--af1d--p09/README.md) | [677346d0](https://github.com/juglanshutao-sudo/codex-random/commit/677346d00d3649128b9601f7429ea091ab0076b1) | `node tests/engine.cjs`<br>`python3 -B tests/browser.py` | 4 项通过<br>Chromium 端到端流程通过 |
| [P10 Burr Field](../../../burr-field--af1d--p10/README.md) | [79c8107d](https://github.com/juglanshutao-sudo/codex-random/commit/79c8107dec4227e5c1469e37ba140ce8b892db21) | `python3 -B -m unittest discover -v` | 7 项通过 |
| [P11 Taper Atelier](../../../taper-atelier--af1d--p11/README.md) | [7bfd837a](https://github.com/juglanshutao-sudo/codex-random/commit/7bfd837a037572d9a84465cd8c9d8bc511e38b72) | `node tests/pattern.test.js`<br>`python3 -B tests/browser.py` | 10 项通过<br>Chromium 端到端流程通过 |
| [P12 Stem Apprentice](../../../stem-apprentice--af1d--p12/README.md) | [6f4bc897](https://github.com/juglanshutao-sudo/codex-random/commit/6f4bc897c7a36286d7faf09d55aa5dda948ceedd) | `python3 -B -m unittest discover -v` | 11 项通过 |
| [P13 Cell Reckoner](../../../cell-reckoner--af1d--p13/README.md) | [da82df18](https://github.com/juglanshutao-sudo/codex-random/commit/da82df18b4172bbf2f1fba84849099f8def98c3f) | `python3 -B -m unittest discover -v` | 10 项通过 |
| [P14 Splice Folio](../../../splice-folio--af1d--p14/README.md) | [7367a6a2](https://github.com/juglanshutao-sudo/codex-random/commit/7367a6a2b49a5a0e09530a002ee583817164ea31) | `python3 -B -m unittest discover -v -s tests` | 7 项通过 |
| [P15 Escapement Room](../../../escapement-room--af1d--p15/README.md) | [ebedd8c5](https://github.com/juglanshutao-sudo/codex-random/commit/ebedd8c5675d72b306f212460bdbafceac1e95a7) | `node tests/engine.cjs`<br>`python3 -B tests/browser.py` | 五关 328 组配置，以及路由、窗口、回放检查通过<br>Chromium 端到端流程通过 |
| [P16 Tableau Post](../../../tableau-post--af1d--p16/README.md) | [fd1fa121](https://github.com/juglanshutao-sudo/codex-random/commit/fd1fa12198ce384a0ae55958c6d4ac43906fe7eb) | `python3 -B -m unittest discover -v -s tests` | 17 项通过 |

所有浏览器流程均从本机静态入口打开。两款游戏实际完成对局或全部关卡、存档重开和回放。纸艺工具测量生成的 SVG 和 PDF。每个项目的独立复验证据、挑战输入、限制与演示见[交付表](report.md)。发布版本在上述项目 README 后附了导航，并单独更新了规范元数据。
