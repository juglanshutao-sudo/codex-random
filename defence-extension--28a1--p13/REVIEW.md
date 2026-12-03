# 阶段记录

## V0 · 两个出错风险

目标是验证“最大基数代替包含极大”和“对零个外延直接使用全称量词”在哪种输入下失效。先实现可单独执行的定义级程序 v0.py，在本机 Python 3.12.14 运行 `python3 -B v0.py > evidence/v0.jsonl`。四个输入是 mutual、cycle、unequal 和 empty，均随项目提供。

判定条件为互攻有两个单元稳定集、三环的 stable 清单为空而 preferred 清单含空集、不等基数的两个极大集均被保留、空图的 stable 清单含空集。输出逐条满足条件。在三环上 Python 的全称量化返回真、外延数为 0；在 unequal 上只取最大基数会遗漏 {a}。原始结果见 [v0.jsonl](evidence/v0.jsonl)。此阶段尚无 CLI 或动态查询。

## V1 · 端到端求解、改边和见证

实改包括有限图位集求解、grounded 轮次、改边差异、中文和 JSON 输出、正反外延见证、查询入边及成员反击、独立三值标号与重命名检验。实验对含自环图验证语义，对无自环穷举验证改边假设。实际运行记录与命令如下。

```bash
python3 -B defence.py samples/hearing.json --query 应开放 --add 有顶棚 雨天质疑 > evidence/v1-demo.txt
python3 -B defence.py samples/hearing.json --query 应开放 --add 有顶棚 雨天质疑 --json > evidence/v1-demo.json
python3 -B defence.py samples/mutual.json --query a --remove b a > evidence/v1-remove.txt
python3 -B defence.py samples/cycle.json --query a --json > evidence/v1-cycle.json
python3 -B defence.py samples/aspartix.json --query a > evidence/v1-aspartix.txt
python3 -B verify.py > evidence/v1-tests.txt 2>&1
python3 -B experiment.py > evidence/v1-study.jsonl
```

6 组测试通过。无自环三点图的 576 个改边与查询配对中，6 例通过不接触查询点的新边同时翻转三语义的可信与怀疑归属。尚待独立评审。16 点为教学实现的硬上限，扩展到大规模竞赛实例需改用其他搜索策略。
