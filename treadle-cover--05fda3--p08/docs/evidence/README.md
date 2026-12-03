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

## V2 私有段兼容

workflow_review 提供一项阻断复现。在 examples/sampler.wif 末尾追加如下内容，两个入口在 V1 分别报告 ConfigParser 第 44、45 行 parsing errors 和 not enough values to unpack。变量仅为私有段，基线为同一未添加段的样本，期望相同 48 格摘要。

```text
[PRIVATE LOOM NOTES]
Toe clearance measured after retying.
No change to shaft numbering.
```

现由两个解析器各自识别私有段界限。普通文本、重复的私有字段均可通过；遇下一段标题即恢复核心解析。在段末与段中插入，编译状态同为 optimal，48 个交点的 SHA-256 均为 8896553b35da7dbf2836e2a30ba80bc387403edd745fabb03f9d23e6c0988561。把非法裸文本挪回 LIFTPLAN 时两个解析器均拒绝。Python 3.12.14，执行 `python -B -m unittest discover -s tests -v`，完整原始输出见 v2-tests.txt。

## V3 闭环脚谱

固定板上在可选位置最少的一梭切开循环，枚举该梭所有合法脚位。对剩余梭序做最短路动态规划，把末脚位到所取起点的距离加入终值，再把脚谱还原成文件梭序。每个合法闭环都对应其中一次选择，所以对固定板精确。跨板是否最优继续取决于整板预算。一次性模式仍从外侧踏板上方出发。

Python 3.12.14 下执行以下命令，结果文件见 demo/tim-cycle，测试原始输出见 v3-tests.txt。

```sh
python -B treadle.py examples/tim14.wif examples/ten.json /tmp/p08-tim-loop --budget 1000 --cycle
python -B verify.py examples/tim14.wif demo/tim-cycle/woven.wif
python -B -m unittest discover -s tests -v
diff demo/tim/tieup.csv demo/tim-cycle/tieup.csv
```

绑绳表字节相同。单趟脚谱从 (1,9) 到 (8,9)，把整张脚谱重复时，每圈成本 28 格；循环脚谱从 (1,9) 到 (1,9)，全圈 26 格，均双踩 5 梭、核对 224 个交点。两个大例的全局最优性均未知。反例固定三板分别绑框 1、2、3，先提 1+2、再提 2+3，往返强制脚位 (1,2)、(2,3)，闭环 4 格，末梭返回首梭贡献 2 格。若要求末脚位必须等于首脚位会把本例错判为无解。

独立的 tests/test_cycle.py 对微型题枚举每块板的全部综框子集、每一梭全部按法及各梭脚位的完整笛卡尔积，对闭环逐边直接求和。4 例与编译器全局结果一致，包括受限双踩与空提综。另测单梭、单踏板、非零返回和已发表的 14→10 算例；合计 13 项测试通过。当前未纳入首轮摆位、周期末卸机与脚伸展体感，也没有实机试织数据。
