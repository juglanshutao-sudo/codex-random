# Finiteglass 最终独立复验

评审 /root/p04，2026-12-01 UTC，CPython 3.12.14/Linux。用 git archive 734104a6ed7b8007763af4a0a680b307729577e8 finiteglass--fe49a5ab--p16 提取实际受审版本到 /tmp/fe49-04-final-check。没有改动项目文件。

- 在该目录运行 python3 -B -m unittest discover -s tests -v，6 组均通过。用 V1 生成并保存的原始歧义输入再次执行 python3 -B finiteglass.py run /tmp/fe49-p16-04review/ambiguous.json '[]'，返回 2，stderr 提示 minimization report requires exactly machine, origin_map, unreachable, implicit_sink。原来会静默识别为拒绝空词的嵌套机器。完整 minimize 报告另存 ../min16.json 并送回 compare，与原 JSON 数字机等价、退出 0。**混合 schema 缺陷已关闭。**
- 独立编写数值表 Moore 反复细化参照，不调用产品的可达性、步进或划分函数。固定随机种子 61165，180 张 1–41 态、三符号的部分转移表，显式补陷阱，比较完整成员划分（包含陷阱、排除不可达状态）。全部吻合。独立运行 python3 -B /tmp/fe49-04-final-check/review16.py，原始输出在同目录 results16.txt。
- 对单符号深链分别以 128、384、768 个声明状态运行三次，最后一个状态接受且无出边。每个原态有唯一的最短接受距离，隐式陷阱永不接受，故理论最小状态数分别为 129、385、769。新旧划分均全为单元素块。独立 Moore 的中位经过时间分别为 6.689、57.699、245.962 ms，新的完整 minimize 和成员映射提取分别为 0.309、1.015、2.829 ms。在该机器与这些深链上，新实现明显更快；其他数据上的时间未经此轮测量。

有效输入上最短词的 V1 独立检查与现行回归均通过，本次的歧义回执、深链新算法和独立基线一致。核查范围内通过。
