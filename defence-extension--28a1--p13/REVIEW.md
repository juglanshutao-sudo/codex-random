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

## V2 · 纠正文本见证的名称边界

独立评审在冻结提交 a14f9e4e 复验了语义结果，并指出可读证书把 `{a,b}` 和仅含论点 `"a, b"` 的外延打印得完全相同。[独立原文](reviews/systems-v1.md)

将评审输入存为 samples/punctuation.json，在原代码运行 `python3 -B defence.py samples/punctuation.json --query 'a, b' > evidence/v2-before.txt`。随后统一集合、查询、改动边、入边及反击边的名称显示，含标点的名称使用 JSON 引号与转义。扩充测试覆盖带箭头、双引号、花括号、反斜线的名称。复跑同一命令得到 [v2-after.txt](evidence/v2-after.txt)，与 [v2-before.txt](evidence/v2-before.txt) 可直接比较。运行 `python3 -B verify.py > evidence/v2-tests.txt 2>&1`，7 组通过。此时尚待缩小全局枚举与外部求解器参照的差距。

## V3 · 按任务取解和真实 ASPARTIX 对照

新增 tasks.py，对弱连通分量求解，通过乘积得到 CE/SE/DC/DS 的计数或单个见证；改图时缓存复用节点和边完全相同的分量。含 40 对互攻点及一个孤立点的 81 点合成图，预期全局 stable 数为 2⁴⁰。实测为 1099511627776，加孤立点自环后为 0，当次重算 1 个分量并复用 40 个。preferred 仍有 2⁴⁰ 个，00a 的正反见证数各 2³⁹。本地测试核对单个见证确实从每一对选一个，也检验合并与拆分分量时的缓存处理。至多三点的 531 个含自环图上，12 种单项任务和完整枚举相符。

```bash
python3 -B verify.py > evidence/v3-tests.txt 2>&1
python3 -B verify_tasks.py > evidence/v3-task-tests.txt 2>&1
python3 -B tasks.py samples/pairs40.json CE-ST --add 孤立 孤立 --json > evidence/v3-count.json
python3 -B tasks.py samples/pairs40.json DS-PR --query 00a --add 孤立 孤立 --json > evidence/v3-skeptical.json
python3 -B tasks.py samples/empty.json SE-ST --json > evidence/v3-one-empty.json
python3 -B tasks.py samples/cycle.json DS-ST --query a --json > evidence/v3-no-stable.json
PYTHONPATH=/tmp/p13-clingo-28a1 python3 -B compare_aspartix.py /tmp/p13-aspartix-28a1 > evidence/v3-aspartix.jsonl
```

两套测试分别为 7 组及 4 组。外部运行使用临时安装的 clingo 5.8.0 以及从 ASPARTIX 官网获取的 3 份编码，8 张图共 24 次外延族比较均相同。复现命令及可核对的来源见 [REFERENCES.md](REFERENCES.md)。单次本地任务仍枚举每个分量的局部子集；单个大连通分量和原生竞赛协议仍在范围之外。提交独立终审。

## 冻结版本终审回执

已在声明范围内通过。经验证的代码提交为 366c02388968d747db0f9d2b188e2ebea8c6f545。

- [/root/systemscheck 的复验记录](reviews/systems-final.md)
