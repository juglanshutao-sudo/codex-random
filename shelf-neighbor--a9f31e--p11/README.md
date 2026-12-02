# 书架邻居 · Shelf Neighbor

为图书策展者从匿名借阅 CSV 中生成读者书单和单本书的同借邻居。每条推荐能查回贡献书、共同读者数、两端支持数与热度先验。策展者可以标记一笔录入错误，保存新模型，再核对书单分数与统一留出集上的表现。负责人为 P11，需求依据、三个设计参照和预设失败边界见 [设计记录](DESIGN.md)。

## 运行原创演示

需要 Python 3.10+ 标准库。下列命令在本项目目录运行。示例中的人名和书名全部虚构，演示文件由本项目创作，可按 CC0 1.0 重用。[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

```sh
python3 evidence/demo.py
python3 -m unittest discover -s tests -v
```

手工复核从切分、保存、重开到纠错的完整流程：

```sh
run_dir=$(mktemp -d)
python3 shelf.py fit examples/loans.csv "$run_dir/before.json" --cutoff 2024-01-01
python3 shelf.py recommend "$run_dir/before.json" Aster -k 3
python3 shelf.py related "$run_dir/before.json" 'Reed atlas' -k 3
python3 shelf.py evaluate "$run_dir/before.json" examples/loans.csv -k 1
python3 shelf.py mark examples/loans.csv "$run_dir/ledger.json" e05
python3 shelf.py fit examples/loans.csv "$run_dir/after.json" --cutoff 2024-01-01 --ledger "$run_dir/ledger.json"
python3 shelf.py recommend "$run_dir/after.json" Aster -k 3
python3 shelf.py evaluate "$run_dir/after.json" examples/loans.csv -k 1
python3 shelf.py mark examples/loans.csv "$run_dir/undo.json" e05 --restore --previous "$run_dir/ledger.json"
```

本例把 e05 视作误录。Aster 的首选仍为 *Lantern coast*，其中来自 *Reed atlas* 的共同读者从 2 人降至 1 人；热度项与另一条邻边的分母也随训练数据重新计算。若要恢复模型，使用最后生成的 undo.json 再训练。输出路径必须是新文件。修正清单和评价绑定原始 CSV 的 SHA-256，重训拒绝排除留出期事件。[完整输出](evidence/demo.json)

## 排序与解释

输入按 UTF-8 CSV 的四列 `event_id,date,reader,item` 读取。日期需为 YYYY-MM-DD，事件号唯一，匿名读者和书号按字符串匹配并保留前导零。每人每本书在训练中最多投一票，重复借阅在回放中仍逐笔计数。切分日零时起进入留出集，源文件无需按时间排序。训练只需要该日期前的数据；如要作配对评价，训练和评价应传入含留出期的同一个 CSV。

令 c 为同时借过源书与候选书的人数，a 和 b 为分别借过这两本书的人数。每条邻边贡献为 round(1,000,000 × c/√(ab) × c/(c+5))。热度项为 round(1,000 × b/训练集中最大单书人数)。整数舍入采用 Python 的最近偶数规则；先逐项舍入，再相加。score_units 为账目中的整数之和。热度对照仅用热度项。两种方法同时排除已借过的书，分数相同时依次按单书人数降序和书号字典序。缺乏历史或有效邻边时，返回未借热书。单本书查询只列共同读者支持的关系，未知书或孤立书返回空列表。候选不足时只返回实际数量。

模型是可重开的 JSON，含训练读者历史和稀疏物品对支持数，须与借阅记录一起保存在馆方受控目录。建图成本与每位读者不同借书数 d 的 d(d−1)/2 之和成正比，超长历史会带来二次增长。当前实现为内存内批处理。书目、可借库存和读者满意度均未纳入模型。

## 真实借阅回放

Irma Ibrahim 的 2018–2025 匿名借阅数据包含 52,394 次借阅，按 CC BY 4.0 发布。保留源文件 MD5，转换时检查月份、英文星期和小时，生成事件号并将日期改为 ISO 格式。这里仅提供转换方式和聚合评价。训练模型和逐条原始记录都应在项目目录外复现。[数据及许可](https://zenodo.org/records/19692688)

```sh
data_dir=$(mktemp -d)
curl -fL --retry 2 'https://zenodo.org/records/19692688/files/time_based_borrowing_share.csv?download=1' -o "$data_dir/loans.csv"
python3 evidence/probe.py "$data_dir/loans.csv"
sh evidence/replay.sh "$data_dir/loans.csv" > "$data_dir/replay.json"
diff -u evidence/real.json "$data_dir/replay.json"
```

固定 2024-01-01 作为切分日，得到 46,863 次训练借阅、15,099 本训练书及 115,467 条非零边。静态前十书单覆盖接下来的 5,531 次借阅，直至 2025-04-09。hit@10 的分母是相应组的所有借阅笔数；MRR@10 将每笔命中的 1/名次求和再除以同一分母。对 307 次训练已借书以及 1,809 次训练目录外借阅，两种方法均记零命中。重复留出记录视为多笔交易，无法由现有字段单独辨认续借与误录。

| 留出组别 | 事件 / 读者 | 邻居命中 | 热度命中 | 邻居 MRR@10 | 热度 MRR@10 |
|---|---:|---:|---:|---:|---:|
| 全部 | 5,531 / 1,843 | 40 (0.723%) | 7 (0.127%) | 0.002666 | 0.000225 |
| 有训练历史 | 2,451 / 528 | 33 (1.346%) | 0 | 0.005507 | 0 |
| 无训练历史 | 3,080 / 1,315 | 7 (0.227%) | 7 (0.227%) | 0.000405 | 0.000405 |

邻居推荐覆盖 2,816 种训练书目，热度对照覆盖 11 种。此次全事件命中增加 33 笔，但 5,491 笔仍未命中。冷读者占 3,080 笔且两者相同；对训练目录外新书，系统没有书目内容可用于提名。结果只适用于该日历切分与数据来源，尚未验证跨馆泛化、真实用户接受度或同意范围。[原始聚合报告](evidence/real.json)

## 阶段证据

| 阶段 | 难题与实施 | 验收和剩余差距 |
|---|---|---|
| V0 | 在拟合前固定设置，以独立脚本双格式解析、验证星期和月份、统计跨切分候选与配对规模 | 所有 52,394 行通过月优先解析，日优先有 31,720 行无法解析；热读者有 1,377 笔可推荐留出事件，119,649 个配对实例低于预设上界。[原始输出](evidence/v0.json) |
| V1 | 从数据转换至重训、重开模型和双方法回放，输出整数可加账目与冷热分组 | 原创演示、8 个测试与真实留出回放通过。低绝对命中、冷启动和单馆单切分是现有限制。[测试输出](evidence/v1-tests.txt) |
| V2 | 按独立评审重现伪造共同人数的模型；统一模型重开校验，逐边比对二元历史重建的支持数 | 原模型格式与原汇总兼容。损坏、缺边、重复、自相矛盾的模型会报错。[修复与复验](evidence/v2.md) · [独立评审](docs/reviews/p15.md) |
| V3 | 对同一批留出事件按候选可达性、训练支持人数做两套互斥分组 | 原始分母仍为 5,531。独立读者集合交集审计重现两套分母；最终 11 项测试通过。[聚合明细](evidence/strata.json) · [测试](evidence/v3-tests.txt) |

## 哪些借阅有足够线索生成推荐？

策展者可以在 `evaluate` 后追加 `--strata`，查看邻居证据可用范围与热门书影响。以下是真实回放的事后诊断。两套分组均覆盖原来的全部借阅，输出保留各方法命中数、命中率、MRR 与共同命中数。每次借阅在每套分组中只计一次。

| 留出书与切分时训练历史的关系 | 事件 | 邻居前十命中 | 热度前十命中 |
|---|---:|---:|---:|
| 训练目录外 | 1,809 | 0 | 0 |
| 读者训练期已借 | 307 | 0 | 0 |
| 冷读者，书在训练目录 | 2,038 | 7 | 7 |
| 热读者，未借候选，与历史书无同借边 | 1,170 | 0 | 0 |
| 热读者，未借候选，至少一条同借边 | 207 | 33 | 0 |

207 笔有同借边的事件占全部 5,531 笔的 **3.74%**。在这个有直接模型线索的子集中，前十找回 33 笔（15.94%）；整体前十命中率仍为 0.723%。热读者无边书可由热度项补入，此次测试中均未命中。按目标书训练期不同借阅人数再次分组，支持人数为 0、1、2–4、5–19、≥20 的借阅数分别是 1,809、1,065、1,493、1,135、29。33 笔新增命中由前三个非零低支持组分别贡献 14、11、8 笔；两法共同命中的 7 笔均属于 ≥20 人组。[逐组分母与指标](evidence/strata.json)

对有历史读者，这一结果支持让策展者优先检查带同借证据的候选书单，包括训练时很少人借的书。对新书或无边书，这次回放无法用同借关系支撑个性化排序。这些事后分组描述候选和训练历史之间的关系，不能提供读者接受度或展示推荐后的因果效应。

```sh
sh evidence/replay.sh "$data_dir/loans.csv" --strata > "$data_dir/strata.json"
diff -u evidence/strata.json "$data_dir/strata.json"
python3 evidence/check_strata.py "$data_dir/loans.csv" "$data_dir/strata.json"
```

验证脚本只读真实原件与汇总表，直接通过书籍读者集合求交建立独立分组；不导入模型或评价代码。重开模型会同时核对配对数与存储的历史。若报告模型损坏，应从受控原件和已审核的修正清单重新运行 fit，输出到新的文件。[V2 复现记录](evidence/v2.md) · [独立分母核验](evidence/v3-check.txt)

[独立评审、修正情况与最终复验](docs/review.md)
