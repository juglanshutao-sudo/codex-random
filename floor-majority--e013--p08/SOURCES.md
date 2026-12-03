# 资料、样本与差距

查阅日期为 2026-12-03。查阅时打开了以下组织的原始页面或 PDF，逐项对照计算方式。样例保留背号和数值，赛事名称用于定位原表。

| 参照 | 实际查阅位置和能力 | 本地对照与差距 |
| --- | --- | --- |
| DanceSport Australia 计分员教程 | 在 PDF 中搜索 “Breaking Majority Ties in Single Dances”、“How to allocate tied place markings” 和 “Answer 07-01”。教程提供五位裁判的多重同票表、九位裁判的 3.5 分工作表和练习答案。[教程](https://www.dancesport.org.au/accreditation/candidate_info/scrutineering_tutorial.pdf) | `dsa34`、`dsa36`、`dsa07-01` 由上述表的裁判列转录。三次核对六对选手的全部结果。教程还涵盖预赛和多舞总评，本项目范围为单舞决赛。 |
| Kansas City Dance Classic | 主办方 Rules 页的 General Format and Entry Divisions 说明赛事采用 Skating System。Guide 的 Ranking Couples in an Individual Dance 解释九裁判示例、票数相等时比较和，并说明赛后公布裁判表。[赛事规则](https://kansascitydanceclassic.com/rules/) · [参赛指南](https://kansascitydanceclassic.com/ballroom-dance-guide/) | 复算其正文列明的前四名票，A 和 C 各有 5 票，A 的名次和 16，C 的名次和 14，C 领先。该检查仅用正文明确给出的入围票，未补造全体九位裁判的身份或完整票表。 |
| AAU 2024 DanceSport Handbook | 在手册中查找 “The Allocation of Positions in Each Dance”，连读印刷页 51–52 计分条款。决赛裁判须对全部选手给出唯一序位。多人在同列过半时分配连续席位，然后从下一列检查其余选手。并列者仅在本组向下比较，穷尽后平均占位。[2024 手册](https://image.aausports.org/handbooks/Dance/2024AAUDanceSportHandbook.pdf) | 输入检查能拒绝裁判列缺失、未登记选手、名次重复和空票。程序只复算已登记的有效场次，赛事级的裁判资格和编排要求由主办方确认。 |
| DanceSport Australia 公布的 2025 DME 全国锦标赛 | 打开第 117 项成绩单，读第 1 页下方 Waltz 裁判表并核对上方 Results。2025-06-28，悉尼市政厅，六对成年资深组教练学生选手，裁判 A–K；多数为 6。[第 117 项原始 PDF](https://dancesport.org.au/dsl/results/2025/dme_national/results/results/117.pdf) | `dme117` 转录 66 个序位。上方公布的顺序为 228、366、237、161、222、211。程序从原票独立复算，六席全部吻合。对照只涵盖该场次。 |

## 权利与依赖

本项目的原创 Python 代码和测试使用 [MIT 许可证](LICENSE)。运行时仅依赖 Python 标准库。样例 CSV 中来自公开赛事成绩和教学例题的数字事实按上表标明出处。原资料的文字、版式、标志及图片权利归各发布者。第三方页面及 PDF 的内容不随程序分发。无训练素材、第三方字体、图像、运行时网络服务或嵌入式赛事软件依赖。`invalid-duplicate.csv` 是在 DSA 多重同票数据上有意改动一票的无效测试件。

V2 的 `dme117-training-revision.csv` 是按评审意见制作的模拟更正。它只互换 B 裁判给 222、237 号的两票。V3 的 `dsa34-training-ledger.json` 则仅故意改动一次计算记录，供复核者检查原票一致、最终名次也一致时，是否仍能发现中间步骤的差错。两份练习文件均由项目制作。正式赛果及教学原表以上列链接为准。
