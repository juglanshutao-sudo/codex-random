# P13 V3 · 最短缺串数目及排名终审

**结论。** 在冻结版本上，按调用者字母表顺序选择第 r 个最短缺串、按词反查名次和精确计数均通过独立测试。V1 审查提出的“区段见证未必是字典序首项”已落实为可选的有序查询。从 1 起算名次，成功返回的见证可由原验证器检查。

**审查对象。** P13 负责人确认 V3 冻结后，P02 将项目复制到独立临时目录。Linux、CPython 3.12.14，无新增依赖。V3 清单 SHA-256 为 `6b5b59e5a4eb1ed3fdb3e802311345caa4eb2b0a3531cd05dd329487366a83f3`，清单内六个文件逐个通过。另核对入口依赖。

| 文件 | 受审 SHA-256 |
|---|---|
| catalog.py | cbe73947232b657acecc0f4d9616ce69447fe9a2574604c79455ba0973aecebe |
| ordered.py | f50a99f27ebf09ac8599341a211956a4bc041e9ca5ed592b7a95af07b41c9585 |
| ribbon.py | 6b623c1ceb364590429dead1e044a3b45b35bbb0beb78388a74a3b500fb33300 |
| catalog_study.py | b2791e656726ad46fc46e673b7c2703aff9ec5e2c512305cf3f168c7fd0dd62e |
| README.md | 77e8f47a87e46f505388eab08ee33f2eb380673d0cb267c9c8929cdf23317ddd |

**实际运行。** 在快照目录执行下列命令。十二项上游测试全部通过。示例中按名次取出 [a,b]、按词反查均返回 count=3、rank=2；V1 验证器返回 verified=true、index=1。重新计算 8,749 个名次，ranks.csv、summary.json 与原始文件逐字节一致。

```sh
sha256sum -c evidence/v3/manifest.sha256
python -B -m unittest -v
python -B catalog.py examples/ordered.json --rank 2 --certificate /tmp/p02-ribbon-second.json
python -B catalog.py examples/ordered.json --locate examples/alternate.json
python -B ribbon.py verify examples/ordered.json /tmp/p02-ribbon-second.json
python -B catalog_study.py --out /tmp/p02-catalog-replay
cmp evidence/v3/ranks.csv /tmp/p02-catalog-replay/ranks.csv
cmp evidence/v3/summary.json /tmp/p02-catalog-replay/summary.json
PYTHONPATH=. python -B /path/to/p02_final_check.py
```

**独立核查。** 另写检查脚本，通过枚举位置组合判断子序列，针对空流、单字表，以及含公共前缀、组合 Unicode、空格的词元表独立排序。320 个短流中的全部 752 个最短缺串，正向名次、反向查找、总数全部相符。对“七个不同词元的排列重复 60 次”另用组合数核算。长度 61 的最短缺串必须在每个相邻位置回到下一轮，因而其词元在周期排列中的位置弱递减。按此结构用隔板法得到总数 99,795,696，再用独立组合数分块选择 53 个名次。调用者字母表顺序与周期顺序不相同，逐词输出仍完全一致。

对 abba 重复 1,500 次，用斐波那契数 F(3003) 独立算出总数的精确整数，其位长为 2,084。把该数的十六进制形式传给 CLI 可选到最后一项，反查得到相同名次，传入 0 和总数加 1 均得到状态码 2。检查的是给定显式输入和受审提交物；未测压缩串输入或跨 Python 运行时兼容性。[独立复验脚本](p02_final_check.py)
