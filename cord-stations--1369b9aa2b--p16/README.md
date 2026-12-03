# 曲线里程钉 · Cord Stations

在连续的三次 Bézier 制图路径上按绝对里程打点。例子是一段衣片下摆的毫米中心线：从左端开始每 20 mm 做一个核对标记，末尾的 160 mm 是故意放在路径之外的站点。

**读示例**　[可打印的站点图](examples/hem.svg) · [逐站精确回执](examples/hem.receipt.json) · [控制点和站距](examples/hem.json)

## 运行

需要 Python 3.10 或更新版本。生成证书与 SVG 仅用标准库。SVG 按可用画布等比缩放，适合校对站点顺序与相对位置。水平线由宽度定比例，垂直线由高度定比例；整条路径为一个点时，点位于绘图区中央。打印实长随页面设置而变。

```sh
python cord.py examples/hem.json --json receipt.json --svg stations.svg
python cord.py examples/hem.json --budget 3
```

省略 `--json` 时，程序把完整 JSON 写到标准输出。下摆样本全长约 140.987 mm。20 mm 站在第一段，140 mm 站在第三段；160 mm 越界，图中只有回执行。序号从 1 开始。

### 复核已保存的站点

随项目附上的回执生成于 V1。使用 Python 标准库即可重算其每一项几何保证：

```sh
python audit.py examples/hem.json examples/hem.receipt.json examples/hem.proof.json
# {"verified": true, "leaves": 378, "stations": 9}
```

自己的图稿可一次写出图、回执和证明：

```sh
python cord.py examples/hem.json --json receipt.json --svg stations.svg --proof partition.json
python audit.py examples/hem.json receipt.json partition.json
```

交给复核者原始路径 JSON、回执、证明和独立脚本 `audit.py` 即可。证明以原文件字节的 SHA-256 绑定输入；保存时须保留其原始编码与空白。证明中每段的两行深度序列分别描述初始与最终叶划分。核验器检查完整覆盖、二进制对齐、最终划分包含初始边界，再用原三次多项式两端的值和导数重建每片控制点。随后从头累积向外舍入的双界，核对总长、各站点参数区间、位置框、见证、残差上界与状态。输出成功退出 0，字段或划分不符退出 2 并指出失败位置。核验验证给定划分的几何保证；细分发生的实际时间顺序无需传送。旧回执可按原输入和预算补生成证明，再直接核验旧文件。

多个输出目的地必须各自独立于输入文件及其他输出。相同路径、符号链接和已有硬链接别名都会被检出。写入前先在各自目录预写文件并备份旧件，普通提交错误会逆序恢复旧件或移除刚生成的文件；恢复自身也出错时，错误信息列出需手动取回的备份。每个目标由同目录锁保护。进程被强制终止或断电可能留下锁及临时文件；确认没有运行的写入进程后再检查并清理。跨目录的多文件替换有短暂的逐项可见期。此恢复机制针对运行中的普通 I/O 失败。

### 准备路径

`unit` 是量纲标签，`segments` 给出 1 至 256 段，每段依次为起点、两个手柄与终点，必须首尾相接。输入支持有符号整数、十进制和带引号的有理数如 `"1/3"`。坐标使用同一平面、同一单位，图中的 y 轴向下。`stations` 是最多 256 个从路径起点累计的绝对里程；保留输入顺序和重复项。`tolerance` 是正的绝对长度容差。输入对象可参见示例。仅处理普通三次多项式路径；有理数是控制点坐标，未引入有理曲线权重。外部 SVG 的变换、圆弧转三次段及拟合误差需由输入者处理。

### 读回执

所有区间均闭合，分数字符串能被 Python 的 `fractions.Fraction` 无损读取。

| 字段 | 用途 |
|---|---|
| total / total_width | 真总长的下界、上界及区间全宽。total_certified 表示全宽已达容差。 |
| parameters | 每个可能含站点的段号和局部参数范围。跨段边界可返回多行，零长段可返回完整 [0,1]。 |
| bbox | 真站点的轴对齐位置框 [xmin,ymin,xmax,ymax]。diameter_upper 用宽加高界定框内任意两点欧氏距离。 |
| witness | 选中段、参数和其精确曲线点。prefix 包住该参数处的实际里程，residual_upper 是该里程相对目标的绝对误差上界。 |
| leaves / base_leaves | 最终叶数和总长细分阶段叶数。budget_reached 说明用满叶预算，精度须读各自状态。 |

`certified` 保证站点存在、框直径上界和见证里程残差都在容差内。`coarse` 保证存在，附当前已达到的粗界。`existence_unresolved` 表示距离落在总长的不确定尾部，站点若存在则在所列框中。`out_of_range` 表示负数或肯定超出总长。达不到精度、或单个站点越界时仍写完整回执，进程正常退出；输入结构和文件错误退出 2。默认预算 4096 片，最大 65536，预算至少等于输入段数。

## 证书怎样成立

1. 对有理控制点做精确二等分 de Casteljau。叶片的端点弦长是下界，控制折线长是上界。平方根若是有理数则精确表示，否则以整数平方根在共同有理网格向外夹逼。
2. 优先细分弧长上下界差最大的叶，累计所有叶的宽度。预留站点定位空间，首阶段目标是全局宽度不超过容差的八分之一。按路径顺序累加上下界，真前缀里程落在各自区间内。
3. 只要叶起点下界 ≤ 站距 ≤ 叶终点上界，就保留该叶。若相等情形强制站点在非恒定叶的端点，仅保留那个点。全部候选叶的控制点凸包包含其子曲线；取所有候选控制点的坐标极值给出 bbox。继续细分候选叶，直到达到容差或预算/细分阈值。存在性由目标 ≤ 总长下界证明。
4. 见证是第一个候选区间的左端点。对所有真实站点，框直径同时界定见证到该站点的平面误差。尖点和低速区允许宽参数区间；用户要求的精度以坐标单位计量。

## 实验与复核

```sh
python evidence/v0.py
python -m pip install mpmath==1.3.0  # 仅复核需要
python -B verify.py
python -B -m unittest -v test_cli test_outputs test_audit test_svg test_svg_order
```

[V0 实验](evidence/v0.json) 对 x(t)=8t³ 表明，整段长上下界完全一致，直接按比例代入 t 仍会留下 63/64 的里程残差。V1 按真前缀区间反求。[高精度对照](evidence/v1-reference.json) 使用 50 位 mpmath 对导数模长作 Gauss–Legendre 数值积分，并独立二分反求，不调用产品的几何细分函数。它是样本对照，任意输入的保证来自上面的区间论证。含直线、回折、平面尖点、零段、复合段、远离原点的平弧、预算不足，另测尺度与反向关系。V4 在真实 SVG 和 Inkscape 导出的 PNG 上复核极小与极大尺度的标记位置。[SVG 坐标](evidence/v4-after.json) · [PNG 标记像素](evidence/v4-raster.json)。V5 另测乱序、重复、粗界及尾部未定的站点，逐项核对实际 SVG 坐标、标号与框。[顺序回归](evidence/v5-after.json) · [栅格复核](evidence/v5-raster.json)。源码与结果摘要见 [版本记录](evidence/iterations.md)。

## 对照与来源

- 查阅 Gravesen 作者所在大学收录的论文摘要：子段弦长和、子段控制折线长和可夹逼总长，随细分收敛。这里保留双界并向前缀传播。论文进一步讨论估计值的渐近精度，产品未采用能量估计。[DTU 论文条目](https://orbit.dtu.dk/en/publications/adaptive-subdivision-and-the-length-and-energy-of-b%C3%A9zier-curves/)
- 查阅 W3C SVG 2 §4.4.3 的 getTotalLength 和 getPointAtLength：绘图软件以用户单位指定沿途距离，规范的距离查询会把越界请求截到端点。本工具在回执中显式标出越界，供操作者发现错误的标记数。[SVGGeometryElement](https://www.w3.org/TR/SVG2/types.html#InterfaceSVGGeometryElement)
- 查阅 Inkscape 扩展库的 bezierlength、beziertatlength 和圆弧转三次段精度提示。单段长度与按长度求参数是现成扩展工作方式；这里给连续段追加参数范围和绝对误差回执。未实现 Inkscape 插件或 SVG 导入。[inkex.bezier](https://inkscape.gitlab.io/extensions/documentation/source/inkex.bezier.html)

[独立 V1 审查](../_lab/batches/20261202-1369b9aa2b/reviews/P16/root-v1.md) · [V2 输出恢复测试](evidence/v2-tests.txt) · [V3 篡改、尺度与历史兼容测试](evidence/v3-tests.txt)

代码、示例控制点、图稿和说明均为本项目原创，采用 [MIT 许可](LICENSE)。第三方参考材料和可选测试库各自保留原许可。
