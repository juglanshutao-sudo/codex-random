# 书芯进退尺 · Fold Allowance

> V3 交付记录 · [独立复验与冻结源码](../_lab/batches/20261202-2a9598eba2c8/acceptance/P15.md) · [批次展页](../_lab/batches/20261202-2a9598eba2c8/index.html)

骑马订小册裁齐书口后，内张的外侧留白可能比封面窄。输入阅读顺序 PDF、成品尺寸和每一手的测量值，即可将版心逐层向书脊平移。你可以编辑页序、插空、分手、比较纸材，再交付带裁切线的双面拼版和可量测校样。

[内张校样图](evidence/inner-proof.png)上沿的黑色刻线标出零位，两组橙色刻线分别向脊移动 12 pt，合计 24 pt。随附原创 16 页小册《The folded edge》介绍折样工序，每页有独立文字、矢量图和页码。[校样 PDF](example/output/proof.pdf) · [制版 PDF](example/output/press.pdf) · [分张报告 CSV](example/output/sheets.csv) · [分层标定表 CSV](example/output/calibration.csv) · [阅读顺序原稿](example/fold-notes.pdf)

## 从原稿到小册

需要 Python 3.10+、PyMuPDF 1.26 系列。校验脚本还用到 Poppler 的 `pdftotext`。在本目录运行以下命令。

```bash
python -m pip install -r requirements.txt
python -B booklet.py example/fieldbook.json my-proof
python -B booklet.py example/two-saddles.json my-two-saddles
python -B booklet.py example/profile.json my-calibrated-proof
```

1. 复制一份工单，用 `source` 指定相对**工单文件**的单页 PDF 路径。`trim_mm` 必须与源页一比一相符，`sheet_mm` 是展开承印纸。成品双页左右对接，折线及四边裁切位置居中。示例将 128 × 172 mm 的页放到 297 × 210 mm 横向 A4 上。
2. 在 `order` 中按最终**阅读顺序**填写从 1 起计的源页码。可重复页码，可用 `null` 插入有意的空白。省略该字段即采用全部源页。各手的容量合计应等于页序长度或多出至多 3 页，结尾会补空白。CSV 将逻辑书页和 PDF 的源页分列。[两手编辑实例](example/two-saddles.json)
3. 每一手填写 `sheets` 和一种 `basis`。每张对折纸占四个书页。将 `inner_safe_mm` 设为原稿容许侵入的最窄脊侧余量。超限时报出手号与位移，停止导出。软件按声明检查，实际文字、底色和跨页图片的余量请在校样中核实。
4. 打开 `proof.pdf` 检查文字方向和页序。上沿黑色短线是零位，下方橙线是输出位置，两线端点的横向差为该页位移。下沿 50 mm 线的每格为 1 mm。A/B 是同一张的正反面，文件按手号、外张到中心、A 面再 B 面排列。更换输出目录后重新打样，可以保留两次结果。
5. 在通常的横向纸上选择双面短边翻转、100% 或实际尺寸，关闭驱动层的小册拼版和自动缩放。先用一张检查翻面后文字均朝上并量校尺，再印 `press.pdf`，该文件保留切线和中折标。一手内由外到内套叠，各手分别折，再依手号堆放。多手文件用于分手生产，各手直接套成一大册会改变厚度和页序。

## 应该填哪一种量

| basis 字段 | 输入 | 四张例，逐张每页位移 |
|---|---|---|
| `caliper_mm` | 同纸多张的总厚度除以张数，单位 mm。每加一层，用一张纸的厚度作为单页位移增量的初估。 | 0.15 mm → 0、0.15、0.30、0.45 mm |
| `measured_edge_mm` | 用该手实际纸、张数和设备折白样，从同一侧量最内与最外纸的书口差，填单侧 mm 数。 | 0.90 mm → 0、0.30、0.60、0.90 mm |
| `edge_profile_mm` | 依外张至内张填写各张相对于外张的单侧书口差，单位 mm。中间未量的张填 `null`。相邻已量位置间作直线插值。 | [0, 0.2, null, 1.2] → 0、0.2、0.7、1.2 mm |
| `spread_pt` | 设备若给整跨页收进量，填其非负幅度，单位 pt。Adobe 的负爬移 −24 pt 在此填 24。1 pt = 25.4/72 mm。 | 24 pt → 0、4、8、12 pt |

从外往内，层号 `d = 0 … n−1`。纸厚模式给出 `d × 纸厚`。实测模式采用 `d/(n−1) × 最内层单侧量`，整跨页模式先折半再插值。PDF 横轴向右为正，同一印面的左页为 +dx，右页为 −dx，收进的跨页量为 2dx。每一手重新从零开始。单张任何纸厚均得零，单张填写非零实测差会报错。报告中的 dx 统一为 mm，`input` 的单位由 `basis` 给出。逐层模式的 `input` 仅填该张的原始观测，插值层为空。

## 可复核的结果

```bash
python -B scripts/v0.py
python -B scripts/verify.py
python -B scripts/read_demo.py
```

- V0 用手算的 8 个印面页对与 Adobe 示例检验层位和单页单位。外张为 16|1、2|15，中心为 10|7、8|9。[实验输出](evidence/v0.txt)
- V1 走工单、排页、两个 PDF、CSV 的整个流程。用 Poppler 读取原稿及两个成品的正文字符边界，再用实际位置减去其零位。容差 0.002 pt。四张例的 16 次左右位移均吻合，亦从校样 PDF 矢量路径读出各面的标尺、上下刻线。[导出坐标](evidence/press-coordinates.csv) · [测试结果](evidence/v1.txt)
- 两手实例的外层都归零，第一手最内层单侧 0.85 mm。第二手纸厚由 0.16 换到 0.31 mm 后，只改变第二手的内张。另覆盖单张、插空、自动尾补和八类错误输入，使用真实 CLI。
- **实体试印范围**：本次完成原稿、逐页 PDF 几何和量尺的数字核验。没有在真实印机上试印、折装、裁切或测量书口。示例 0.85 mm 属演示输入。纸张压缩、纹向、折页压力、双面套准和打印驱动缩放仍须通过该机型的实物折样确定。

### V2 页框原点修复

独立评审提供了一份 90 × 130 mm 的文件，MediaBox 和 CropBox 在 PDF 用户空间均为 [0 10 255.1181 378.50395]。V1 将两种 API 坐标系直接比较，误拒了该文件。V2 统一比较坐标系；复跑评审脚本后该件成功出片。新增正、负、双轴三个原点，逐面反读校样与制版中的正文横纵坐标，容差 0.002 pt，另设真实窄裁框验证仍有诊断。[修正前失败](evidence/v2-before.txt) · [六组复测](evidence/v2.txt) · [评审样本复跑](evidence/v2-review-repro.txt)

### V3 从一叠折样建立逐层标定

纸厚估算和只量最内张都假设位移均匀增加。若能量到部分中间层，逐层模式可保留实测的位置。按工单从外到内给每张标号，用同纸同设备做白样，纸脊靠齐、保留书口原边。在同一侧、同一高度，从**外张书口**量至各目标张的纸边。各值都与外张比较。填入 `edge_profile_mm`，首张固定为 0，末张必填，缺测的中间张填 `null`。已量的相邻两张可以一样厚，也可以有相同书口差。若读数逆序，工具会指出发生倒退的两张，供原位复量。

示例观测是**合成演示数据**。同样的最内张 1.2 mm，如果只用首尾均摊，中间两张为 0.4、0.8 mm；实测第 2 张为 0.2 mm，将第 3 张的插值改为 0.7 mm。制版与校样的正文都随之平移，校样左下告诉操作者该张使用 MEASURED、INTERPOLATED、CALIPER 或 SPREAD。[工单](example/profile.json) · [逐层校样](example/profile-output/proof.pdf) · [可打印制版](example/profile-output/press.pdf) · [标定结果](example/profile-output/calibration.csv)

| calibration.csv 字段 | 印制者如何复核 |
|---|---|
| `signature`、`sheet_outer_1` | 按手找纸，张号从外张 1 开始。 |
| `method`、`observed_edge_mm` | 区分录入的读数和插值；空白表示该张没有录入单侧读数。 |
| `anchor_from_sheet`、`anchor_to_sheet` | 对插值张，找到两张实际参照纸。对实测张，两个编号相同。 |
| `applied_edge_mm`、`applied_spread_mm` | 分别为一页与左右跨页的应用量。 |
| `endpoint_linear_mm`、`vs_endpoint_linear_mm` | 用同一手首尾均摊作基准，负差值表示该张比均摊少移。 |

从 V2 运行逐层工单会拒绝该字段，[原始记录](evidence/v3-before.txt)保留了这条差距。V3 用 Poppler 反读两份 PDF 的正文，核对第三张的 0.7 mm、报告中相邻量测纸编号 2 与 4，以及相对于首尾均摊的 −0.1 mm。另测等值层、单张第二手、五种非法输入，再复跑既有路径，总计八组通过。[V3 测试](evidence/v3.txt)

### 三个比较对象

| 手册及查看方式 | 制作中的问题 | 对应检验 |
|---|---|---|
| [Adobe InDesign](https://helpx.adobe.com/indesign/desktop/print/print-booklets/adjust-creep-settings-in-booklets.html)，阅读 16 页负爬移算例 | 把整跨页 −24 pt 误读成每页 24 pt 会加倍补偿 | 四张、封面固定、每页 0/4/8/12 pt，读回 PDF 正文位置 |
| [Kodak Workflow](https://workflowhelp.kodak.com/display/PRIN110/New%2BImposition%2BDetails%2Bdialog%2Bbox)，查阅同纸同设备折样及内外书口测量说明 | 折压使同种纸材也可能产生不同的实际书口差 | 提供单侧实测值和纸厚模式，用同一份原稿分别导出、重测 |
| [Fiery Booklet Maker](https://help.fiery.com/FD.bookletmaker/7.x/en-us/GUID-E311710D-EEBE-409B-8504-DA4FDB151BAC.html)，查阅骑马订、分组骑马订书口缩窄说明 | 厚纸、多页、分组以及过窄页边影响裁后内容 | 每手独立归零，校样保留固定裁边，检查声明的脊侧余量 |

### 支持的文件范围

接受单页、左装订、无旋转、有效页均为相同成品尺寸且 CropBox 与 MediaBox 相同的可读 PDF。需印出的批注和表单应先扁平化。文字与矢量按原页放置，越过书脊的图像按本页框裁断。生产文件适合有白边的小册。出血、专色分色、PDF/X 认证、胶订与右装订均超出本版范围。承印纸宽至少 160 mm，展开双页左右各有 5 mm、上下各有 16 mm 的空间容纳页外标记。

项目负责人 `/root/p15`，目录 `fold-allowance--2a9598--p15`。导出入口为 `booklet.py`，折手与单位换算在 `geometry.py`，演示工单在 `example/`，核查脚本与结果分别位于 `scripts/` 和 `evidence/`。
