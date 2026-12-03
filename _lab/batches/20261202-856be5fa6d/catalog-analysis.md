# 20261202-856be5fa6d 历史项目与共享选题登记核对

主仓基线为 `436ec0b8cd312866dffca63d97bc39883b2d591d`，协调基线为 `ca8c01d86d96fb012ecb6b796170d90e2c4ac2f5`。批次分支的启动提交 `bbd3f8e` 只新增两份批次说明，简要索引相同。

## 索引覆盖

在主仓 Git 全树的 43,634 个受控文件中，按原构建器入口归纳得到 1,183 个目录。与 `_lab/catalog/projects.json` 的 1,183 个唯一目录逐项比对，差集为空。根目录下 992 项有规范元数据，63 项从 README 建档，另有 128 项在 `projects/<目录>/project.json`。1,183 项均有机制摘要，421 项有关键词，1,120 项有项目 ID。此轮主仓基线只核对了全树路径与简要索引，稀疏检出显式承诺的源内容须在整合时检验哈希。

共享登记的 1,124 个当前槽位有唯一目录。1,120 项与主仓的项目 ID、目录完全对应；63 个 README 历史项目仅有主仓索引。4 个仅见协调登记的项目是序号 1140 至 1143 的方向量化 Greenwood 间距检验、平移栅格面积、重叠模式先达概率、首位数字对。实际目录为 `angle-bin-spacings--88ba674b--p01`、`lattice-area-shift--88ba674b--p02`、`pattern-race-odds--88ba674b--p03` 和 `leading-digit-pairs--88ba674b--p04`。

`registry/*/events` 有 27 个事件文件，其中 20 个与当前槽位共享声明 ID，6 个封存已替换题目，1 个记录开发检查点。另有 2 个批次交付 JSON。查重工具默认保留封存题目并注明事件状态。状态字段的历史写法有差异，例如 1,120 个有元数据项目已进入主仓，但协调记录中仍有部分标记 `in_progress` 或 `in_review`。

## 类别和机制

| 索引类别 | 数量 |
|---|---:|
| C 实用独立软件 | 281 |
| F 工程与科研 | 264 |
| G 基础系统 | 190 |
| B 完整游戏 | 128 |
| D 创作工具 | 123 |
| A 视觉与交互作品 | 78 |
| E AI 工作流 | 56 |
| 历史 README，未统一分类 | 63 |

下表在主仓与本期有效登记合并后的 1,187 个目录中，逐目录匹配索引摘要或登记核心机制，每组每目录最多计一次。不同组可以交叠。计数受用词影响，适合定位已有路线和邻近项目。外观、标题及项目自报的差异说明均未参与这组计数。

| 机制组 | 摘要命中 | 示例词 |
|---|---:|---|
| 二进制数据与校验 | 36 | 字节、二进制、binary、checksum |
| 动态规划 | 26 | 动态规划、dynamic programming |
| 音色与多声部 | 25 | 音色、声部、合成声、timbre、synthesis |
| 图路径与可达性 | 10 | 最短路、可达性、拓扑排序、shortest path |
| 随机模拟与重采样 | 10 | 蒙特卡洛、Monte Carlo、bootstrap、重采样、置换检验 |
| 几何轮廓与三角剖分 | 10 | 多边形、凸包、polygon、triangulation |
| 约束传播与组合匹配 | 9 | 约束传播、二分匹配、最大匹配、exact cover |
| 有限状态与自动机 | 4 | 有限状态、自动机、finite-state、automaton |
| 网点、套准与显影 | 4 | 半色调、网点、套准、显影、halftone |
| 区间估计 | 2 | 置信区间、置信带、confidence interval、confidence band |

## 候选词查重

`catalog_search.py` 只读两个本地仓库的当前 HEAD。每次解析各自的已提交快照，输出两个基线哈希、命中数、来源、登记序号、状态及机制节选。连续英文用引号括起，中英文同义词各作一个参数。默认是任一词命中，先按同项目命中词数排序，再按字段及稀有度排序。`--neighbors` 扩展到登记中的相近项目陈述，`--all` 要求同一个项目命中所有检索词，`--json` 给出源文件路径。终判仍需比较用户操作、机制、输入和输出。

```sh
python /workspace/recon-856be5fa6d/catalog_search.py --limit 5 'Turnbull' '区间删失'
python /workspace/recon-856be5fa6d/catalog_search.py --neighbors --json 'Greenwood' '平方间距'
```

## 稀疏整合和验证

在独立整合工作树合并项目改动，并将待整合项目元数据加入 Git 索引。脚本从当前 Git 索引推导原构建器会读取的全部元数据和历史 README。使用加法扩展稀疏清单即可保留原有工作范围。

```sh
python /workspace/recon-856be5fa6d/catalog_sparse.py --repo "$PWD" > /workspace/recon-856be5fa6d/catalog-integration.patterns
git sparse-checkout add --stdin < /workspace/recon-856be5fa6d/catalog-integration.patterns
python _lab/catalog/build.py
python /workspace/recon-856be5fa6d/catalog_sparse.py --repo "$PWD" --verify
```

该流程适用当前非锥形稀疏工作树。保留原来的稀疏规则和当前批次目录。整合工作树须能访问其部分克隆所需的 Git 对象。若整合基线有新项目，按最新基线重新计算清单。基线的 1,183 个源文件和 3 个构建/产出文件已由 `git sparse-checkout check-rules` 逐路径验证，准确命中 1,186 个文件。四个项目的临时仓库测试另实际检出、运行仓库原始构建器并核对 SHA-256 与两个派生文件。故意移去一个历史 README 后，独立清单检验报出其目录。
