# 袖山走缝台 · Sleevewalk

```sh
python3 -m http.server 8130 --bind 127.0.0.1
```

在浏览器打开 [本机工作台](http://127.0.0.1:8130/)。初始纸样选中前刀口到肩点。拖动袖山圆点改变顶点，拖动方点改变曲率。左右图线的尺寸栏立即重算。键盘可 Tab 选中控制点，以方向键移动 1 mm，Shift 加方向键移动 5 mm。

工作台供纸样制作者在裁布前检查对应刀口间的净缝线。点击表格任一区间，在该段按相同弧长百分比移动两根游标，模拟在本段内均匀分配吃势。右侧显示各自行走的实际毫米数。吃势是袖山长减袖窿长。目标由使用者按面料、款式和试缝经验输入，每段各有上下限。

## 第一次核对

1. 打开 **Study pattern → Cancellation study**。前段多 8 mm，后段少 8 mm，整圈相等，表格给出两处超差。
2. 把前段容许上限从 0 改为 8，超差段数从 2 变成 1。切回 **Tailored sleeve**，拖肩点或曲率把手，观察相邻段是否越界。
3. 用 **Save JSON** 保存编辑后的净缝线、刀口和目标。**Open pattern** 可恢复文件。页面底部也可直接编辑 JSON 并应用。
4. **Export 1:1 SVG** 导出两条净缝线及对应刀口编号。使用支持 SVG 物理单位的排版或制图软件，按 100% 输出，再用尺量 50 mm 校准线。纸张小于画幅时请选足够大的纸或由打印软件平铺。

命令行可从同一份用户输入生成测量报告与毫米图纸。

```sh
node cli.js examples/tailored.json sleeve.svg > measurements.json
python3 verify.py
```

[原始纸样](examples/tailored.json) · [分段报告](evidence/tailored-report.json) · [原比例图纸](evidence/stitching-lines.svg) · [桌面操作图](evidence/desktop.png) · [窄屏操作图](evidence/narrow.png)

## 输入及测量约定

`units` 固定为 `mm`。所有坐标采用 SVG 平面方向，向右、向下为正。外边界含缝份时，请先取得实际缝合线。`stations` 依次列出前腋点、刀口、肩点、后腋点等用户命名点。`targets` 的每个 `[min,max]` 属于相邻两站之间的吃势范围，负值表示此段袖山允许短于袖窿。

`cap` 与 `arm` 各自有起点 `start`、有序开放边 `edges`、以及站点对应的顶点索引 `marks`。索引 0 为起点，第 i 条边的终点是第 i 个顶点（边从 1 计数）。允许轮廓含无刀口的中间顶点。两条线可以分别按相反方向存储，沿同一物理方向给出单调的 marks 即可。首末站必须覆盖整条开放缝线。

| 一条边的 JSON | 几何 |
| --- | --- |
| `{"to":[30,40]}` | 从上一顶点画直线 |
| `{"c":[[10,0],[20,40]],"to":[30,40]}` | 指定两枚控制点的三次贝塞尔 |
| `{"via":[3,4],"to":[0,5]}` | 从上一顶点经过 via 再到终点的圆弧，三点需非共线 |

前两个标注点共用同一顶点、逆序范围、缺少首末标记、退化圆弧及零长边都会给出错误。输入限制为每条线 128 边、2–33 个标记、各坐标绝对值至多 10000 mm。SVG 仅平移分开两条线，每个 viewBox 单位对应 1 mm；顶点、控制点和弧形保持原尺寸。

## 可复验的计算

- 直线取欧氏距离，圆弧取经过中间点的有向圆心角绝对值乘半径。三次贝塞尔递归二分，端点弦是长的下界，控制折线是上界；把允许误差同步平分，直到本段上下界间距小于容差的两倍。每边默认容差 0.001 mm，深度保护为 24。逆弧长用二分求参。
- V0 原始探查保存在 [可执行探查](evidence/v0-probe.js) 和 [当时结果](evidence/v0.json)。两段 30–40–50 三角形斜边都长 50 mm，袖山两段为 58 与 42 mm，合计相等。半径 20 mm 四分之一圆长为 10π mm。
- V1 的 Python 验证器另用每条三次曲线 5000 小段的复合折线近似核对八条原始边，接受误差 0.001 mm。Node 检查反向储存、非均匀参数直线形贝塞尔、圆弧中点、段内中间顶点以及六类无效输入。CLI 还核对两条导出净缝线与毫米画幅。[验收脚本](verify.py)
- 实操中，拖动肩点让前刀口至肩点从 81.09 mm 变到 84.75 mm；保存后的 JSON 重新导入完全相同。原始工作单有一处超差。浏览器也运行了局部抵消样例与 390 像素宽界面。可选实操重放依赖 Python Playwright 和 Chromium，通过 `python3 evidence/replay.py` 执行；加 `--capture` 可刷新证据。[实操数据](evidence/interaction.json)

## 参照、需求与设计

观察来源分别描述了净缝线上的刀口对应、吃势分区和最后的布料操作。三条链接均于 2026-12-02 打开阅读。我们据此推断在纸样调整时立刻看到分段差额能减少重复手量；尚未进行用户效率试验。

| 实际查阅 | 对应实现 | 可见差距 |
| --- | --- | --- |
| [NMSU《Sewing Sleeves》Plain Set-In Sleeve](https://pubs.nmsu.edu/_c/C211/index.html) 区分袖型，按刀口以上区域处理吃势 | 分段设置目标，净缝线含肩点 | 未进行实体试袖或织物收缩试验 |
| [Sewing & Craft Alliance《Set-In Sleeves》页 1](https://www.sewing.org/files/guidelines/12_295_set_in_sleeves.pdf) 对齐前后刀口、肩点和腋缝后抽紧袖山松量 | 编号站点成对对应，纸图与测量表共用索引 | 标记采用编号，尚未转成单剪口/双剪口符号 |
| [Threads《The Sleeve-Cap Seam and the Armscye》步骤 1–4](https://www.threadsmagazine.com/project-guides/fit-and-sew-tops/the-sleeve-cap-seam-and-the-armscye) 在净缝线上实测成对段长，展示不同区段的吃势分配 | 可变形三次曲线、逐段容许区间和差额 | 尚未模拟复杂多片袖、布纹布向或改片后的穿着表现 |

四种构图在 [界面设计记录](docs/design.md) 对照。实现采用纸样工作台，让制版时连续的曲线和审读时离散的刀口数字处在同一视图。三份项目输入均为作者自制的合成原始几何和手算试件，可随本项目自由复制使用。未重发上述来源的纸样或插图。网页零第三方运行依赖。CLI 测于 Node.js 24.22.3（MIT），验收测于 Python 3.12.14（PSF），可选自动操作使用 Playwright 1.62.0（Apache-2.0）及系统 Chromium 156（BSD 等多种上游许可）。

当前证据覆盖计算、浏览器实操和 SVG 毫米单位。50 mm 校准条须在最终打印设备上实量；页面图线按视口缩放，实际使用以导出的图纸为准。

## 用 +8 mm 吃势反求一对新刀口

用 **Open pattern** 载入 [目标吃势试件](examples/ease-plan.json)，选择 Front → Shoulder。原段袖窿长 50 mm，袖山长 58 mm，目标吃势 +8 mm。展开 **Place a paired notch**，填站名 `Ease mark`、袖窿距离 `25`、刀口前吃势 `6`，点击 **Place paired notch**。

系统从同一始站分别量取袖窿 25 mm 和袖山 31 mm。新刀口是纸样几何中的一对实体顶点。两段吃势分别为 +6 和 +2 mm，整圈仍为 0 mm，后段原有的 −8 mm 仍可见。袖窿刀口坐标为 (15, 20)，袖山为 (31, 0) mm。若前段输入的吃势令袖山距离越过段尾，工作台原样保留当前纸样，可以修改数值重试。

每次拆段后，靠前小段的目标固定为输入的吃势，靠后小段的目标上下限各减去该值，两段合计仍等于原目标区间。可继续添加刀口并调整小段目标，亦可保存 JSON 以重开。导出 SVG 会把新刀口连同编号和完整站名一起画上。[下载的纸样](evidence/paired-notch.json) · [实测段长](evidence/paired-measurements.json) · [原比例走缝图](evidence/paired-notch.svg) · [桌面](evidence/v3-desktop.png) · [窄屏](evidence/v3-narrow.png)

V2 已用 Chromium 重放独立审查发现的长站名裁切反例。合法上限 40 字的中英文站名按字素分行后，实际图纸上的字框位于 124 mm 宽纸内，校准线为 50 mm。V3 对直线、圆弧、三次贝塞尔按弧长定位，分别用线性插值、原弧二分和 de Casteljau 分割出原几何的两段，成对标记可沿相反储存方向插入。与 Threads 分段检查工作流相比，现在可以在数字纸样上指定一部分实际吃势的落点，然后在带编号的纸图上找到它。面料上的实际收拢和穿着效果仍需试缝。

```sh
python3 verify.py
# 可选浏览器复验（Chromium 和 Playwright）
python3 evidence/revision-replay.py --v3
```

[修订记录与逐项证据](docs/design.md) · [实际导出测量](evidence/v2-long-labels.json) · [操作回放结果](evidence/v3-operation.json)

[独立初审、修正记录与冻结版本复验](REVIEW.md)
