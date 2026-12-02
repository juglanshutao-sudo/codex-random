# Traverse Book · 导线平差工作底稿

把已定向的平面方位角、水平距离和控制点整理成逐边 Bowditch 平差表。外业复核人员可以追溯哪条边分到了多少改正，实习生可以用教材中的真实附合导线逐站核对。原始精度和调整后残差分别保存在底稿中。

## 运行一次真实观测

需要 Python 3.10+，全程使用标准库。在项目目录执行下列命令。第一行生成新目录，第二行从磁盘读回导出的 CSV 和摘要，在相同的控制条件下重算。

```sh
python3 traverse.py adjust examples/willis-control.json examples/willis.csv --out report/willis
python3 traverse.py verify report/willis
```

Willis Street 的实测记录来自 2007 年 UNSW 的学生测量。三边合计 194.6739 m，原始终点比已知 D811 偏西 20.51 mm、偏南 2.74 mm。原始精度 1∶9409.3，通过示例设置的 1∶5000。改正后 ST A 的坐标为 E 336571.121、N 6245405.591 m，与教材给出的毫米位坐标一致。[输入观测](examples/willis.csv) · [控制点与阈值](examples/willis-control.json) · [导出底稿](demo/willis-report/legs.csv) · [闭合摘要](demo/willis-report/summary.json) · [演示及对照](docs/v1.md)

## 用自己的外业记录

复制一份示例控制文件和 CSV，按下表填写。CSV 采用 UTF-8、英文逗号，字段顺序为 `from,to,azimuth,distance`。方位角从**格网北向顺时针**量取，东为 90°，南为 180°。允许十进制度或 `279:23:06` 形式的度分秒，范围为 0° 至小于 360°。

|字段|含义|
|---|---|
|`mode`|环形导线用 `loop`，末站必须回到起点。附合导线用 `link`，并给出另一已知终点 `end`。|
|`start`、`end`|各控制点包含站号 `station`、东坐标 `east`、北坐标 `north`，均在同一个平面坐标系。环形导线省略 `end`。|
|`unit`|全表长度单位，`m` 表示米，`ft` 表示国际英尺。坐标、边长和输出使用同一单位。|
|`min_ratio`|项目要求的最低相对精度分母，必须大于零。例如 5000 表示要求达到 1∶5000。|
|`from`、`to`|沿观测方向连续的两站站名，区分大小写。以首次出现的站名标识一站，只有闭合环的末站可以重访起站。|
|`azimuth`、`distance`|已完成定向及所需角度调整的方位角，和位于坐标平面的正数边长。有格网尺度改正时须先归算距离。|

输入的角度与边长须已完成所需的角度平差、斜距水平化和坐标系归算。经纬度、未定向测回和独立高程观测需要先由相应软件处理。弯曲路线应先取得适合本方法的直线观测段。

## 从观测追到账面坐标

对第 i 条边，以长度 d 和方位角 A 计算 `ΔE = d sin A`、`ΔN = d cos A`。两轴原始闭合差 f 分别等于“各边分量和减去控制终点与起点的已知坐标差”。以总长 L 和二维闭合差长度 |f| 判断质量，|f| ≤ L / min_ratio 即通过，包含恰好相等的情形。闭合差为零时机器摘要将 `zero_misclosure` 设为 true，比例分母用 null 表示。

每边权重为 d/L，两轴改正数均为 −f × d/L。各边原始分量与改正数相加，再从起点累加得到调整坐标。以平移后的局部坐标累计误差。三角函数采用双精度，恰在坐标轴上的方向使用精确分量，十进制后续运算使用 50 位有效数。报告保留至多 17 位有效数，终端仅作显示舍入。任意几何构形仍可能留下极小的数值残差。

|文件|阅读方式|
|---|---|
|`control.json`|该次计算使用的控制参数，可与逐边表一起归档。|
|`legs.csv`|前四列保留输入观测，后接单位、十进制度和长度权重。`raw_dE/N` 为原始分量（表头 `raw_dE`、`raw_dN`），`correction_E/N` 为改正，`adjusted_dE/N` 为改后分量。最后四列是该行末站的原始及平差后坐标。|
|`summary.json`|含观测终点、控制终点、闭合差分量与长度、预设限差、调整前判定、调后坐标和残差。小数以字符串存储，供十进制工具读取。|

## 试一次超限

```sh
python3 traverse.py adjust examples/loop-control.json examples/loop.csv --out report/loop
python3 traverse.py verify report/loop
```

东 100、北 60、西 99、南 60 m 留下正东 1 m 的误差。319 m 的总长对应 1∶319，低于该示例的 1∶1000。报告完整写出，`adjust` 退出码 **1**。末站平差回到 P1 后，摘要仍显示 **FAIL**。

`adjust` 的退出码 0 表示原始精度通过，1 表示超限且报告已保存，2 表示输入、参数或输出错误。已有同名输出目录会收到错误，请选择新目录。`verify` 返回 0 表示保存的计算与重算一致，原始质量仍须查看 `raw_quality`。若表中计算值或摘要与重算不同，它返回 2，并给出失配位置或文件名。复算核对内部算术一致性；外业记录的来源需由交接记录佐证。

## 资料与验证

- [三项参照、来源与处理范围](docs/references.md)
- [V0 风险算例](docs/v0.md) · [V1 演示与验收记录](docs/v1.md)
- [独立手算对照脚本](tests/v0_probe.py) · [CLI 回归用例](tests/test_fieldbook.py)

```sh
python3 tests/v0_probe.py
python3 -m unittest discover -s tests -v
python3 traverse.py verify demo/willis-report
```

## 比较复测前后的站点

`python3 traverse.py compare examples/loop-control.json examples/loop.csv examples/loop-revised.csv` 从同一控制文件重算两版各边，输出原始闭合向量、质量判定和每站调整前后的坐标位移。示例把第三边由 99 m 改为 100 m，闭合差从 1 m 降为零。报告保留原始距离和方位，并区分观测改变与其他站因重新分摊误差产生的位移。不同路线或站序会被拒绝。复测示例由手算四边形构造；不能仅由一个闭合向量断定哪一条现场观测出错。[两版完整逐站对照](demo/revision.json)

V2 修正了读回检验对 JSON 类型的判别。被改为数字 0 的布尔字段和被改为浮点数的整数现在会返回退出码 2。V3 将单次野外观测工作底稿扩展为上述复测比较，示例保留了原始失败与修改后结果。[十项命令行测试](docs/v2-v3-tests.txt)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
