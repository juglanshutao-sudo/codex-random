# 阶段记录

V0 在 Linux、Python 3.12.14 单独验证表格方向与并集机制，预期及变量见 DESIGN.md。网页快照的原绑法 X 为黑格，缩减绑法 X 为栗色格，每张表按行反序读入，按列取整数列表，对公开对应表逐项做集合并集。原始控制输出见 v0.txt。同一计算可用下列命令在随附数表上复跑。

```sh
python -m unittest discover -s tests -p test_compiler.py -k transcriptions -v
```

V1 实现 WIF 两种来源、固定预算整板搜索、对给定板的双脚位置动态规划、约束拒绝、CSV 织谱及独立重读。运行下列命令生成 demo/ 对应的结果，report.json 即原始搜索结果。Tim 14→10 由原始绑法自行搜索，演示用原创穿综和完整 14 梭扫描。限定动作容量无解可查看 demo/no_pair/report.json。边界数据由 tests/test_compiler.py 构造。实机反馈、末尾返回起点与模型外结构尚未经验证。

```sh
python -B treadle.py examples/tim14.wif examples/ten.json /tmp/p08-tim-v1 --budget 1000
python -B treadle.py examples/sampler.wif examples/two.json /tmp/p08-small-v1
python -B treadle.py examples/sampler.wif examples/two_no_pair.json /tmp/p08-nopair-v1
python -B verify.py examples/tim14.wif demo/tim/woven.wif
python -B -m unittest discover -s tests -v
```

独立小型基线从所有 2^4 个绑法中按物理位置枚举，包含无关综框，所有动作均进入位置递推。与编译器比较四种精确最优/无解结果。另测跨度反例、经线变动、第一梭篡改、单踏板、空踩、预算退出。原始测试输出见 v1-tests.txt。
