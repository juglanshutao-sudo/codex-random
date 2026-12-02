# P08 棋谱变例拆页独立功能评审

2026-12-01，项目 `20261201-a77c75db-P08`。独立评审任务 `/root/media_tools_review`，未参与实现，作者 `/root/p08`。候选提交 `8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179`，项目目录树 `665de10e36695bfe9824c9b7b4a93015f60a2b9d`。Linux 6.18.64 x86_64，CPython 3.12.14，项目随附 chess 1.11.2。

**首轮结论为需修正 PGN 词法边界。** 正常三局教案可生成、验证、按原谱重放，错谱、已有题册和篡改保护通过。

## 验收和方法

阅读 README、分支恢复和词法代码、示例 PGN、目标索引和依赖说明。规范 §7 定义星号为独立、自终止的词元，§8.2.5 将分支起点放在被替代着法之前。独立校验脚本从棋谱源树选择索引路径，重新读取所有学生和教师文件，再检验分支起点、每步棋、注释符号、着后评注和终局。[PGN Specification and Implementation Guide](https://www.saremba.de/chessgml/standards/pgn/pgn-complete.htm#c7)

```sh
cd projects/variation-press--a77c75db--p08
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -q
python3 -B /workspace/lab-ops/reviews/P08/functional_check.py "$PWD"
```

内置 6 项通过。build 和另一次进程启动的 verify 均返回 `3 games, 9 exercises, 19 files`。trace 对 `g001-v003` 返回 `lesson.pgn:9:26`、`path 0/1/0/1`。独立脚本重开 9 对导出，学生页均无着法，起始局面、教师页着法和终局均与原谱节点吻合，核对源文件 SHA-256、各题原文行列成功。另手算第三局黑方第 41 回合升马答案，得到 `7K/8/8/8/8/8/8/1n4k1 w - - 0 42`，与索引一致。

人工在学生页末尾追加换行后，verify 退出 2，重复 build 也退出 2，编辑仍保留。恢复原字节后 verify 返回 0。第二局嵌入非法 `1.e9` 时整次 build 退出 2，报第 3 行第 9 列，输出目录未生成。

## 待关闭的问题

**P08-F1，中等影响，责任人为 /root/p08。** 输入 `1.e4 e5*` 加换行，仓库随附的独立 PGN 读入接口能恢复两着，符合规范。公开 build 命令却以状态 2 报 `line 1, column 6: invalid SAN 'e5*'`，合法的紧凑棋谱交付失败。应使星号独立分词，同时维持严格 SAN 校验。以修正候选运行随附脚本，应能成功 build 和 verify，产出与有空格写法相同的答案；两个版本的来源 SHA 自然不同。该快照最后一条断言退出 1，修正提交和复验结果见末节。

源树与导出的通用棋规核算共享项目附带的上游棋规库。升马样例另外按坐标手算，本轮没有使用其他棋引擎或数据库规模棋谱。

## 修正后的独立复验

复验提交为 `72152d20bef5a329585e90e912ba29567449b69d`，项目目录树为 `2c41a44ea84a302db36a31a88ed2eed3d7b75aff`。使用 `git archive` 将固定提交解包到全新临时目录，从其中重新调用相同项目入口。7 项内置测试与独立复验脚本均退出 0。紧凑输入成功生成一局、一题、三个文件，verify 成功；再与带空格的版本对照，题面与答案分别逐字节一致。普通三局 9 题仍可复盘，坏谱无半成品，防重写与篡改检测仍生效。

**P08-F1 已关闭。该修正版本在上述实测边界内通过功能验收。**

再次核对提交 `ad9e9f3057c672c21e5fcdd45324d1e73855425d` 的项目目录树，与上述已执行复验的版本完全相同。

复验脚本与报告同目录。移动报告后可将命令中的脚本路径替换为相邻的 [functional_check.py](functional_check.py)，末尾参数指向相应项目目录。
