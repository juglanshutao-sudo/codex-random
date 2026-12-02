# 帘幅对花裁剪台 · Selvedge

用一卷已打齐头的布制作连续多幅平帘。输入成品高度、上下折边、花回与布卷起始相位，得到按卷长测量的裁剪坐标，再按悬挂编号对接相邻幅。在案台复测粉线后，可以用实测标记重建接缝图。

**[打开裁剪台](index.html)** · [示例裁剪票 PDF](evidence/studio-ticket.pdf) · [比例校样 SVG](evidence/studio-proof.svg) · [实际运行截图](evidence/desktop.png)

![Selvedge desktop](evidence/desktop.png)

## 使用

直接用现代浏览器打开本目录的 index.html。若本机策略限制本地页面，从项目目录启动静态服务，再打开 http://localhost:8000 。运行时无需联网、账号或安装包。

```sh
python3 -m http.server 8000
```

1. 选取样例或用 **Open job** 载入 JSON。所有长度使用毫米。Full widths 输入整幅数；Stitch-line width 输入左右接缝缝线之间实测可见宽度。Finished drop 是上下成品折线的距离。Heading / bottom turnover 分别填上下折边的总用量，双折的两次用量须相加。
2. 在左接缝线上选一个可重复识别的图案标记。向下到下一次相同标记的距离是完整花回。相位是在同一线上从最近一个上方标记向下到测量点的距离。输入布卷齐头处、第一幅所需成品上折线处的相位，两者都应小于完整花回。Usable roll length 填打齐头后实有可用长度。
3. 选择平接、半落、四分之一落或实测落差。实测量是同一高度右接缝相位减左接缝相位，允许负数。查看裁剪票，按 **Cut** 的顺序裁剪，把 **Hang as** 编号写在该幅顶部。Start、End、Top fold、Bottom fold 为从卷首向下的绝对位置。Offcut 是这刀前避让的布长。小屏表格显示上折线，打印票列出上下折线。
4. **Check my marks** 以悬挂顺序核对粉线。按 P01、P02……输入各幅上裁口的卷上坐标，用空格分隔。检查区另绘实测校样，标出错缝、首幅花位差、重叠和超卷。**Use planned starts** 载入最优标记作对照。**Save job** 保留输入及可用的实测值，**Print ticket** 打印裁剪票和已启用的实测检查，**Save scale proof** 输出独立 SVG。
5. SVG 按 1:40 定义实际物理尺寸。若要实尺缩印，以 100% 打印 SVG，关闭适合纸宽，用标尺核验。1000 mm 原布在 1:40 图上应为 25 mm。浏览器中的预览和整张 A4 工作票会缩放以适应容器。

## 可复现的委托样例

| 样例 | 依据与补充假设 | 实际输出 |
|---|---|---|
| [Studio survey](examples/studio.json) | Studio 12 Designs 的公开算例使用 4 个 1380 mm 名义布宽、2300 mm 成品高、上下各 150 mm、720 mm 花回。示例另设可见缝距 1350 mm、卷长 12000 mm，卷首／上折线相位 80／230 mm。[原例](https://biid.org.uk/sites/default/files/How%20to%20Survey%20Windows%20and%20Calculate%20Fabric.pdf#page=9) | 裁 P01、P03、P02、P04，起点 0、2880、6120、9000 mm。用布 11600 mm，其中花位避让 1200 mm，卷尾剩 400 mm。按悬挂顺序裁要 12320 mm。 |
| [Wisteria](examples/wisteria.json) | 采用 Sanderson Wisteria Falls 公开半落规格，名义宽 1370 mm、花回 1670 mm。示例假设缝距 1340 mm 和 3 幅落地窗。[面料规格](https://cdn.sandersondesigngroup.com/cms-upload/pfwhtgum/sanderson-curios_ddb.pdf#page=59) | 三幅按悬挂顺序即可达最短 7490 mm，留尾 2110 mm。 |
| [Manila](examples/manila.json) | 同系列公开 Manila 四分之一落规格，名义宽 1420 mm、花回 435 mm。示例选缝距 1390 mm 和四幅，同款的实物与卷头未测。[面料规格](https://cdn.sandersondesigngroup.com/cms-upload/pfwhtgum/sanderson-curios_ddb.pdf) | 落差 108.75 mm，裁 P02、P01、P04、P03，用布 9992.5 mm，节省 978.75 mm。[校样截图](evidence/quarter.png) |
| [错位粉线](examples/chalk-error.json) | 将 Studio 的 P02 起点向下移 60 mm，保留其余三幅。 | 两条接缝分别偏 +60、−60 mm，最后一条接缝仍为 0。[实测校样](evidence/chalk-check.png) |

两种示意花纹是本项目原创的坐标图案；公开规格用于演算，没有复制品牌面料图像。实际布料应按预定缝线试拼，确认上下方向、起始花位、接缝位置和打齐后卷长。当前范围为同一连续布卷、1–16 个等长整幅、同向下料；样例按平放展开测量。半幅外返、褶裥配花、面料伸缩和印花纬斜需实际制作测量。

## 命令行与算法

Node.js 18+，标准库。命令从本目录运行。JSON 可重新读取；输出包另附每幅上下裁口、成品边和原布／成品相位。

```sh
node cut.js examples/studio.json > ticket.json
node cut.js examples/manila.json svg > face.svg
node cut.js examples/chalk-error.json checked-svg > marked.svg
node test.js
```

返回码 0 表示可行，1 表示输入文件或参数错误，2 表示卷短或实测粉线冲突。返回 2 时仍输出可诊断的完整方案；未提供粉线时请使用 svg 导出计划图。

设卷首相位为 I，上折边 A，花回 R，成品左边的目标相位为 F。上裁口 S 必须满足 (I + S + A) mod R = F；相邻目标增加一幅的落差，再模 R。对每个已裁面板子集记录最早完成的卷上位置。从任何更早卷位出发，下一幅的最早可行起点只会相同或提前，所以每个子集只需一条最早完成路径。回溯得到最短耗卷顺序，复杂度 O(n × 2ⁿ)，固定首幅花位、同一卷、所有整幅同向。相位计算按每毫米 400 个整数刻度，支持 0.01 mm 输入和精确的半／四分之一花回。数值分辨率只为避免边界舍入。

## 浏览器验证

安装 Python Playwright 后，运行 `python3 browser_check.py` 验证操作与导出，运行 `python3 proof_check.py` 验证比例及接缝。两项检查优先使用环境变量 `CHROMIUM` 指定的可执行文件，再依次查找 PATH 中的 `chromium` 和 `google-chrome`，最后使用 Playwright 管理的 Chromium（可用 `python3 -m playwright install chromium` 安装）。操作检查会在运行脚本所在项目的 `evidence/` 下生成截图和 PDF。保留原始验收记录时，请在项目副本里运行。

[工作室参照与立项目标](DESIGN.md) · [迭代和验收证据](EVIDENCE.md) · [独立复验记录](../_lab/batches/20261201-f9ea0616/reviews/P15-review.md)
