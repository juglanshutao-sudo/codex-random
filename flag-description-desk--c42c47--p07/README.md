# 路标说明卡排版台

设线时，山脊线两次经过 31 号点，溪谷线又经过一次。点选其中任一行，将旗标从石群西北侧改到南侧，三次访问的说明随之更新，两条线各自的打点顺序照常计数。桌面左侧选路线，中间校对纸样，右侧编辑共用点。编辑及打印均在本机运行。

![桌面校样与 31 号共用检查点](evidence/desktop.png)

## 使用

使用现代 Chromium 浏览器打开 `index.html`。若浏览器限制本地文件，运行下列命令，打开输出的回环地址。仅需 Python 3，退出时按 Ctrl+C。

```sh
python3 tools/serve.py
```

1. 默认打开自制「北岭森林定向日」。在纸样上点选一行，或用 Tab 定位后按 Enter。D 是地物，G 是旗标位置。右栏的方括号显示受影响的访问编号。
2. 选择「文字」和另一条路线核对影响。「改动对照」保留字段或序列的前后值，支持 60 步内撤销。保存时一并写入最近 75 条改动，重新打开可查。
3. 「编辑访问顺序」可移动、移除或追加访问，也可建新点。另建路线时仍可从同一库追加 31。由「建立空白赛事」开始时，按现场需要依次加入起点、普通点、终点。
4. 选择 5、6 或 7 mm 格宽，A4 或 A5，左侧或顶部装订及中文或英文。俱乐部词表允许按符号编号替换中文读法，词表与版式可一起导入导出。
5. 「保存工程」下载 `.flag.json`。用「打开工程」复开，也可导入受支持的 `.ppen`。「打印双卡」先列全路线的访问序列，指出缺失或放错位置的起点、终点。可点“调整访问顺序”，也可打印带草稿标记的校样。在核对窗口继续打印后，按路线依次生成符号卡、文字卡，长卡在续页重复赛事、路线、比例尺和份页。选择系统“另存为 PDF”、100% 比例、关闭浏览器页眉页脚。每页含裁切框及 50 mm 校准线，实体打印时可用尺复核。

[自制赛事](demo/northridge.flag.json) · [四页 PDF 印样](demo/双卡印样.pdf) · [俱乐部预设](demo/club.preset.json) · [分岔反例](demo/fork.ppen) · [小屏操作截图](evidence/mobile.png)

## 输入范围

读取明确声明 2018 说明标准的 Purple Pen 普通线性路线，依 `first → course-control → next` 访问链重建序列。支持起点、普通点及终点，C–H 栏按所属列校验，E 可保留第二地物，F 兼容符号与数值尺寸，终点支持整行符号。图形使用上游 200 单位坐标系，实际可选集合来自过滤后的 184 条记录（含起终点）。每个工程固定记录描述标准。英文使用上游名称，中文结合上游繁体术语和常用简体词，俱乐部可替换本地叫法。

导入遇到非 2018 标准、分岔、换图访问、断链、自环、未知符号、同栏多项、未支持点类型或无效工程会提示错误，并保留当前工程。只保存说明卡用到的子集；地图、坐标、打孔图案、地图排版及路线长度不进入新工程。工程保存为本工具 JSON。每条路线至多 500 次访问，每工程至多 60 条路线。输入文件上限 2.5 MB。保存为本地下载是保留修改的步骤。

## 现场依据与参照

2026-12-02 直接读取以下材料。昆士兰清单将黑色说明、5–7 mm 格宽、松散纸卡默认 6 mm 及按难度分印文字／符号列为赛前检查。由此推断，同一份访问序列配两种纸卡可能减少手工改线后的错配；本实验验证了数据一致性，尚未测量真实赛事的错误率。[现场定稿清单](https://oq.orienteering.asn.au/purple-pen-pre-finalisation-checklist/)

| 对照与查看方式 | 本项实现与可验证差距 |
|---|---|
| [Purple Pen](https://www.purple-pen.org/) 的原生 XML 示例及其 [正式样例文件](https://github.com/petergolde/PurplePen/blob/bcd20c43c15a1f7746c68fa1ea9c881228ea5aee/doc/userdocs/Sample/Sample%20Event.ppen) | 复原全部五条样例序列及 31 号 D/G 栏。原软件可结合赛事地图、复杂赛制设线，本项集中在线性路线与可携带说明卡。|
| [Condes 的编辑说明](https://www.condes.net/onlinehelp/HIDD_CONTROL_DIALOG.html)，逐项阅读符号盘、删除、同格双符号 | 在网页中可按列选择、清除符号，合成 E 的第二地物及 F 的组合。单一格内两个符号属于未支持输入。|
| [昆士兰发行清单](https://oq.orienteering.asn.au/purple-pen-pre-finalisation-checklist/) 中的尺寸、颜色和难度表 | 已导出黑色双卡、测量 PDF 格距，并保留校准线。验证范围止于数字印样，纸张、驱动缩放和现场分发由使用者实测。|

相邻项目 control-splits 与 forkleg 面向赛后分段或叉线成绩，本项目处理赛前共享点及纸卡。2024 标准另有官方入口，本工具范围为 2018。[IOF 说明标准](https://orienteering.sport/iof/rules/control-descriptions/)

## 设计取舍与阶段记录

比较了地图中心工作区（依赖原图）、路线时间轴（重访清晰但不易校准卡面）、并排双卡（小屏需横移）、单张纸样与共享编辑栏。选择最后一项，使行选择、受影响的路线及字段靠在同一视野。预览薄纸使用黑色表线，浅橙只标记当前编辑行；打印输出清除编辑高亮。纸样是屏幕校阅比例，最终毫米尺寸取自打印布局。

| 阶段 | 假设、变量与失败条件 | 实测与差距 |
|---|---|---|
| V0 | 先将外部样例作为独立基线，按 XML 访问链解码。若五条路线中任一访问不合，或 31 号的 D/G 值不合，就停止制作印样。 | Python 原始提取保留为 [V0 金标](evidence/v0-sample.json)。事件 SHA-256 与所有访问序列可核对，31 号为 2.6、11.1NW。仅验证有序普通路线。 |
| V1 | 以含跨路线共享和重访的自制赛事，分别改 G 栏和访问顺序。对照撤销、下载复开、双卡顺序、A5 续页。格宽实测容差 0.15 mm，失败的分岔导入不得改变现场状态。 | 浏览器实际操作两条路线，三行共享说明联动；工程导出再载入全值相等。最初发现极窄格会被尺寸文字撑开，改用打印定宽表与按字符缩放。5/6/7 mm 独立量取每组连续七段。58 次访问在 A5 上各分 20/20/18 行；桌面和 390 像素小屏均经过实际操作，双卡 PDF 已渲染并目检。 [V1 运行原值](evidence/v1/results.json) · [符号印样](evidence/print-proof.png) · [文字印样](evidence/text-proof.png) |

## V2 与 V3 的修正

**V2，导入失败保留编辑现场。** 在 V1 中，只需删去官方样例访问 6 的 next 目标，White 就会被截成一个起点，旧工程被替换。完整的链尾没有 next 子节点；一旦出现 next，目标必须存在且尚未访问。新的错误提示包括路线名、来源访问编号和错误目标。复验输入覆盖缺属性、空字符串、空白、未知 ID 和自环。逐例通过打开文件控件提交，完整工程、当前路线、选中行、当前视图和撤销栈均与导入前相等。最后载入未改动样例，五条路线的真实链尾均正常结束。[V1 故障记录](evidence/v1/empty-next.json) · [初审原文](reviews/product-initial.md) · [V1 冻结印样](evidence/v1/双卡印样.pdf)

**V3，印前逐线核对。** 导入 [缺终点草稿](demo/draft.flag.json)，点击“打印双卡”，山脊线显示七项访问及“末位缺少终点”，溪谷线显示完整。草稿保留编辑自由，两个对应的印刷页显示草稿原因。将起点、终点分别移到第 2、7 项，可在同一处找到两个访问位置并跳回调整。原始系统打印快捷键同样会生成带标记的 PDF。[印前核对截图](evidence/draft-check.png) · [草稿四页印样](demo/草稿双卡.pdf)

**V3，按实际字高分页。** 使用当前打印字体、格宽、装订留边和表格宽度先排一份量样，量取每行和页头实际高度，再分配整行。58 次访问以 A5、7 mm 及英文输出时，两种版式分别为 21/21/16 行。再将格宽改成 5 mm，赛事和路线使用长名称，多种地物与旗标换成长中文词条。符号版分三页，文字版分六页；PDF 逐页提取 B 栏点号，和原路线逐项核对。三档格宽实测的最大绝对偏差为 0.0027 mm。[V3 原始测量](evidence/results.json) · [长词分页 PDF](demo/长词分页.pdf)

[V3 独立复验入口](reviews/acceptance.md)。现有印前核对可发现首尾顺序和没有普通打点等结构问题；完整但选错普通点的路线仍须设线员逐行核对，实体打印仍须检查 50 mm 校尺。

## 重现实验

需要 Python 3、Chromium、Python 包 playwright 和 PyMuPDF。工具启用随机回环端口。以下命令使用新建临时目录，输出目录若已存在会终止。上游 XML 仅在复现实验阶段下载，不随项目分发。若离线，可省略下载并去掉 `--sample`，其余试验仍可运行。

```sh
p07_tmp=$(mktemp -d)
curl -fLsS 'https://raw.githubusercontent.com/petergolde/PurplePen/bcd20c43c15a1f7746c68fa1ea9c881228ea5aee/doc/userdocs/Sample/Sample%20Event.ppen' -o "$p07_tmp/sample.ppen"
python3 tools/baseline.py "$p07_tmp/sample.ppen"
python3 tools/verify.py "$p07_tmp/result" --sample "$p07_tmp/sample.ppen"
```

## 素材和版本

`assets/symbols.js` 从 Purple Pen 的 [symbols.xml](https://github.com/petergolde/PurplePen/blob/bcd20c43c15a1f7746c68fa1ea9c881228ea5aee/src/PurplePenCore/symbols.xml) 转换。上游修订 `bcd20c43c15a1f7746c68fa1ea9c881228ea5aee`，文件 SHA-256 为 `84b51153333961675cf2de5555e540d2e6360f3735a2ac3e61cdf248b724ad05`。使用 `python3 tools/symbols.py symbols.xml 新文件.js` 可重建，保留 [三条款 BSD 告示](assets/PURPLE-PEN-LICENSE.txt)。测试只使用上游样例赛事的符号和序列，不分发地图或官方说明 PDF。北岭赛事、测试反例、版式、实现和文档为本项目原创，按 [MIT 许可](LICENSE) 提供。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
