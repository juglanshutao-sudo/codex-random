# 20261202-427db095 · 作品与实验

水拓环衬可在浏览器中换色、梳划和重印。折染作品册和键盘定位板可直接打开 PDF。各项目下方的命令在对应源码目录执行。

[批次报告](report.md) · [代码与评审版本](versions.md) · [全仓作品索引](../../catalog/README.md)

## 可直接体验的作品与纸样

### P09　潮退后的环衬

从纸面逐点逆向撤销周期梳齿剪切与累积圆滴排挤，编排一对可重放的水拓环衬。

已通过独立终审 · V3

[运行说明](../../../tide-endpapers--427db095--p09/README.md) · [演示](../../../tide-endpapers--427db095--p09/demo/desktop.jpg) · [独立审查](../../../tide-endpapers--427db095--p09/reviews/product-final.md)

```sh
python -m http.server 4173 --bind 127.0.0.1
```

![潮退后的环衬](../../../tide-endpapers--427db095--p09/demo/desktop.jpg)

### P11　夹板里的雪

双轴手风琴折叠、蛇形层序、夹板与有限染程形成逐层镜像的可追溯蓝白布面。

已通过独立终审 · V3

[运行说明](../../../clamp-indigo-atlas--427db095--p11/README.md) · [演示](../../../clamp-indigo-atlas--427db095--p11/edition/folio.pdf) · [独立审查](../../../clamp-indigo-atlas--427db095--p11/reviews/product-final.md)

```sh
python -B studio.py
```

![夹板里的雪](../../../clamp-indigo-atlas--427db095--p11/evidence/folio-proof.jpg)

### P14　半步枝园

红蓝接地图的精确二进局值，按目标逆向造茎、合成与补差；限料调平谜题比较最省边解，封存后可对弈及逐刀回放。

已通过独立终审 · V3

[运行说明](../../../dyadic-grove--427db095--p14/README.md) · [演示](../../../dyadic-grove--427db095--p14/evidence/puzzle-v3.txt) · [独立审查](../../../dyadic-grove--427db095--p14/reviews/systems-final.md)

```sh
python -B cli.py puzzle
```

![半步枝园](../../../dyadic-grove--427db095--p14/evidence/desktop-v3.png)

### P12　定位板纸样

重放 KLE 行游标与旋转组，将毫米矩形孔经分离轴检测后输出可校准纸样。

已通过独立终审 · V3

[运行说明](../../../switchplate-paper--427db095--p12/README.md) · [演示](../../../switchplate-paper--427db095--p12/demo-seams/proof.pdf) · [独立审查](../../../switchplate-paper--427db095--p12/reviews/product-final.md)

```sh
python3 plate.py examples/four-sheet.json --pitch 20 --hole 14 16 --out demo-seams
```

![定位板纸样](../../../switchplate-paper--427db095--p12/evidence/numpad.png)

## 文件检查与工作流

### P05　线盘余量簿

重放 Marlin 单挤出机坐标与回撤欠量，按物理新料边界和材料参数核算余量并定位源行。

已通过独立终审 · V3

[运行说明](../../../spool-burn--427db095--p05/README.md) · [演示](../../../spool-burn--427db095--p05/evidence/v3-weighing.txt) · [独立审查](../../../spool-burn--427db095--p05/reviews/workflow-final.md)

```sh
python spool.py examples/bp_case.gcode.gz --diameter 2.85 --density 1.24 --available 10
```

### P06　拉伸边线校样

按源图四边像素解析独立伸缩段与固定内边距，将目标像素按最大余数分配给伸缩区，导出两轴分段、实际 PNG 和可用内容框。

已通过独立终审 · V3

[运行说明](../../../ninepatch-proof--427db095--p06/README.md) · [演示](../../../ninepatch-proof--427db095--p06/evidence/compiler-plate.png) · [独立审查](../../../ninepatch-proof--427db095--p06/reviews/workflow-final.md)

```sh
python -B nineproof.py samples/btn_default_normal.9.png 24x48 120x56 --out my-proofs
```

![拉伸边线校样](../../../ninepatch-proof--427db095--p06/evidence/compiler-plate.png)

### P07　词形落点表

从 CoNLL-U 范围、整数与空节点还原表层词形，并把源行与句内字符和 UTF-8 字节半开区间对应，定位与原句的首处分歧。

已通过独立终审 · V3

[运行说明](../../../surface-span--427db095--p07/README.md) · [演示](../../../surface-span--427db095--p07/evidence/french-table.txt) · [独立审查](../../../surface-span--427db095--p07/reviews/workflow-final.md)

```sh
python surface_span.py examples/french-gsd.conllu --sent-id fr-ud-test_00002
```

### P08　分信规则试排

解释带源行的 Sieve 子集，对同一批本地邮件计算两版文件夹集合与命中证据。

已通过独立终审 · V3

[运行说明](../../../mail-rule-rehearsal--427db095--p08/README.md) · [演示](../../../mail-rule-rehearsal--427db095--p08/evidence/v3-repeat.txt) · [独立审查](../../../mail-rule-rehearsal--427db095--p08/reviews/workflow-final.md)

```sh
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail
```

### P10　需量时段复算

跟随 Atom 资源关联复核增量 Wh，经倍率换算后严格检验固定 UTC 需量块的完整覆盖并追溯峰值来源。

已通过独立终审 · V3

[运行说明](../../../demand-blocks--427db095--p10/README.md) · [演示](../../../demand-blocks--427db095--p10/evidence/v3-offline.json) · [独立审查](../../../demand-blocks--427db095--p10/reviews/product-final.md)

```sh
python3 -B demand.py examples/green-button-nine-days.xml statement --origin 2014-01-01T05:00:00Z --minutes 120 --from 2014-01-01T09:00:00Z --until 2014-01-01T13:00:00Z --billed-kw 1.37
```

## 可重做的实验

### P01　晶格和的截断账

周期 NaCl 的双空间 Ewald 球壳求和、截断分项误差与有限项数预算比较。

已通过独立终审 · V3

[运行说明](../../../ewald-split--427db095--p01/README.md) · [演示](../../../ewald-split--427db095--p01/evidence/audit.txt) · [独立审查](../../../ewald-split--427db095--p01/reviews/README.md)

```sh
python3 -B budget.py --budget 300 --tolerance 1e-8
```

### P02　差一格的空圆

带误差界的二维朝向与空圆符号过滤、整数精确回退及未平移四阶行列式独立判官。

已通过独立终审 · V3

[运行说明](../../../incircle-filter--427db095--p02/README.md) · [演示](../../../incircle-filter--427db095--p02/evidence/demo-v3.json) · [独立审查](../../../incircle-filter--427db095--p02/reviews/README.md)

```sh
python -B incircle.py edge-walk samples/ring-edge.json --steps 1
```

### P03　过期队长与二选一

在共享请求轨迹上推进独立 FIFO 队列，取全局同步旧快照做二选一分派，并以即时队长与随机分派计算配对等待差。

已通过独立终审 · V3

[运行说明](../../../stale-supermarket--427db095--p03/README.md) · [演示](../../../stale-supermarket--427db095--p03/evidence/RESULTS.md) · [独立审查](../../../stale-supermarket--427db095--p03/reviews/README.md)

```sh
python -B lab.py replay examples/herd.csv --out out/hand
```

### P04　恒温采样偏向哪一维

组合谐振 Langevin 分裂的离散仿射映射，比较 Lyapunov 固定点、Gibbs 基线与独立物理子步轨迹二阶矩。

已通过独立终审 · V3

[运行说明](../../../thermostat-moments--427db095--p04/README.md) · [演示](../../../thermostat-moments--427db095--p04/evidence/scan.txt) · [独立审查](../../../thermostat-moments--427db095--p04/reviews/README.md)

```sh
python thermostat.py
```

## 编译、枚举与逐拍执行

### P13　质数信使

以分离的寄存器、标签与中转质数，将双计数器条件分支和自环编译为有序 FRACTRAN，独立原始整数机器逐步重放并与源解释器对照。

已通过独立终审 · V3

[运行说明](../../../fraction-courier--427db095--p13/README.md) · [演示](../../../fraction-courier--427db095--p13/evidence/transfer.jsonl) · [独立审查](../../../fraction-courier--427db095--p13/reviews/product-final.md)

```sh
python -B courier.py compare examples/transfer.ctr examples/transfer.frac
```

### P15　陪集排字台

Todd–Coxeter 前向关系扫描、逆向边和重合队列构造右陪集表，独立显式分区校验定义与合并历史。

已通过独立终审 · V3

[运行说明](../../../coset-press--427db095--p15/README.md) · [演示](../../../coset-press--427db095--p15/evidence/walkthrough.txt) · [独立审查](../../../coset-press--427db095--p15/reviews/systems-final.md)

```sh
python -B demo.py my-demo
```

### P16　等候写回

生产者标签重命名、每类独立保留站与非流水执行单元、最老优先的可变宽度写回总线，逐拍回放并与独立顺序解释器对照。

已通过独立终审 · V3

[运行说明](../../../tagged-broadcast--427db095--p16/README.md) · [演示](../../../tagged-broadcast--427db095--p16/evidence/same-register.json) · [独立审查](../../../tagged-broadcast--427db095--p16/reviews/systems-final.md)

```sh
python3 -B replay.py examples/same-register.asm
```
