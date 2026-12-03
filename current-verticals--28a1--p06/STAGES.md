# 实验与迭代

## V0 · 两岸半区是否守恒

假设在 0、2、6、10 m 的非等距断面，岸端宽度若各保留半段，则分区覆盖 10 m，内点宽为 3、4 m。以两点测速替换等均值单点后总量不变，改为反向流速后负贡献应抵消正贡献。独立程序用有理数直接构造中点，没有调用主程序。

```sh
python3 experiments/v0.py
```

输入为 examples 下的 acceptance、paired、reverse 三个 CSV。实际运行保留在 [v0.txt](evidence/v0.txt)，净流量分别为 8、8、−4 m³/s，面积均为 10 m²。本轮只检验积分规则，正式校验和导出留到 V1。

## V1 · 转录至可回查的断面结果

实现严格 SI 表头、岸标、正深内点、单双点互斥、位置顺序、重复号和非自然断面校验。通过临时目录准备两份结果并一并发布。既可从左岸也可从右岸起测，摘要给出逆流抵消和最大绝对贡献行。

```sh
python3 examples/convert_sheet.py > examples/red_creek_si.csv
python3 gauging.py --profile natural examples/red_creek_si.csv demo/red-creek
python3 gauging.py --profile natural examples/paired.csv demo/paired
python3 gauging.py --profile natural examples/reverse.csv demo/reverse
python3 -B -m unittest -v
```

上述为初次生成示例的命令，已有结果可运行 `sh evidence/reproduce.sh` 在新目录回放。完整记录见 [v1-replay.txt](evidence/v1-replay.txt)。7 个测试方法通过，含多个非法输入子例。实务核算的净值和原纸表相差约 0.198%，在 [来源说明](SOURCES.md) 中列出中间舍入的逐行例子。本轮未闭项为独立评审、评审后修订与再验证。

## V2 · 根据独立评审修正发布和诊断

收到 [现场簿回放与原图对照](reviews/practical-v1.md) 后，修正严格 CSV 解码器在遇到未闭引号时缺少物理行号的问题；多行记录也报起止行。发布时先创建所需父目录，使用操作系统的排他目录重命名（Linux 为 renameat2 的 RENAME_NOREPLACE）。暂存期间竞争者新建的空目录保留原 inode。新增总绝对部分流量、最大分区份额；零净流、纵向点读数抵消与静水全部可核查。

运行 `python3 -B -m unittest -v` 得 [11 项测试结果](evidence/v2-tests.txt)，包括在最后一次重命名前用第二个进程创建空目录的实际竞争场景。公开簿最大份额由 [V2 控制台记录](evidence/v2-red-creek.txt) 复算到 6.5042%。本轮仍需把纸表总差分解到每条原始垂线。

## V3 · 逐条定位纸表舍入差

新增可另行使用的 reconcile.py。按垂线号连接两张表，保留双表行号，检查是否漏行、重复、单位混配。用对照表的单位汇报面积与流量差额。公开表复算比纸表高 0.1456 ft³/s，这项总差等于 28 条分区残差之和；绝对差额最大是 40 ft 处的 +0.0494 ft³/s。公开表最大份额与手册印刷页 9 的 6.5% 一致。

```sh
python3 examples/convert_sheet.py --reference > examples/red_creek_reference.csv
python3 -B reconcile.py examples/red_creek_si.csv examples/red_creek_reference.csv > demo/red-creek-comparison.csv
sh evidence/reproduce.sh
```

完整回放包含三个现场簿导出、纸表差额双输出比对、十三项测试；见 [实际记录](evidence/v3-replay.txt) 和 [纸表对照摘要](evidence/v3-comparison.txt)。本轮未闭项为独立复验。跨操作系统发布分支仅在 Linux 运行取证。
