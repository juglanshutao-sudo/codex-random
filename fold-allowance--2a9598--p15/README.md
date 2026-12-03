# 书芯进退尺 · Fold Allowance

骑马订小册裁齐书口后，内张的外侧留白可能比封面窄。输入阅读顺序 PDF、成品尺寸和每一手的测量值，即可将版心逐层向书脊平移。你可以编辑页序、插空、分手、比较纸材，再交付带裁切线的双面拼版和可量测校样。

[内张校样图](evidence/inner-proof.png)上沿的黑色刻线标出零位，两组橙色刻线分别向脊移动 12 pt，合计 24 pt。随附原创 16 页小册《The folded edge》介绍折样工序，每页有独立文字、矢量图和页码。[校样 PDF](example/output/proof.pdf) · [制版 PDF](example/output/press.pdf) · [分张报告 CSV](example/output/sheets.csv) · [阅读顺序原稿](example/fold-notes.pdf)

## 从原稿到小册

需要 Python 3.10+、PyMuPDF 1.26 系列。校验脚本还用到 Poppler 的 `pdftotext`。在本目录运行以下命令。

```bash
python -m pip install -r requirements.txt
python -B booklet.py example/fieldbook.json my-proof
python -B booklet.py example/two-saddles.json my-two-saddles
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
| `spread_pt` | 设备若给整跨页收进量，填其非负幅度，单位 pt。Adobe 的负爬移 −24 pt 在此填 24。1 pt = 25.4/72 mm。 | 24 pt → 0、4、8、12 pt |

从外往内，层号 `d = 0 … n−1`。纸厚模式给出 `d × 纸厚`。实测模式采用 `d/(n−1) × 最内层单侧量`，整跨页模式先折半再插值。PDF 横轴向右为正，同一印面的左页为 +dx，右页为 −dx，收进的跨页量为 2dx。每一手重新从零开始。单张任何纸厚均得零，单张填写非零实测差会报错。报告中的 dx 统一为 mm，`input` 的单位由 `basis` 给出。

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

### 三个比较对象

| 手册及查看方式 | 制作中的问题 | 对应检验 |
|---|---|---|
| [Adobe InDesign](https://helpx.adobe.com/indesign/desktop/print/print-booklets/adjust-creep-settings-in-booklets.html)，阅读 16 页负爬移算例 | 把整跨页 −24 pt 误读成每页 24 pt 会加倍补偿 | 四张、封面固定、每页 0/4/8/12 pt，读回 PDF 正文位置 |
| [Kodak Workflow](https://workflowhelp.kodak.com/display/PRIN110/New%2BImposition%2BDetails%2Bdialog%2Bbox)，查阅同纸同设备折样及内外书口测量说明 | 折压使同种纸材也可能产生不同的实际书口差 | 提供单侧实测值和纸厚模式，用同一份原稿分别导出、重测 |
| [Fiery Booklet Maker](https://help.fiery.com/FD.bookletmaker/7.x/en-us/GUID-E311710D-EEBE-409B-8504-DA4FDB151BAC.html)，查阅骑马订、分组骑马订书口缩窄说明 | 厚纸、多页、分组以及过窄页边影响裁后内容 | 每手独立归零，校样保留固定裁边，检查声明的脊侧余量 |

### 支持的文件范围

接受单页、左装订、无旋转、有效页均为相同成品尺寸且 CropBox 与 MediaBox 相同的可读 PDF。需印出的批注和表单应先扁平化。文字与矢量按原页放置，越过书脊的图像按本页框裁断。生产文件适合有白边的小册。出血、专色分色、PDF/X 认证、胶订与右装订均超出本版范围。承印纸宽至少 160 mm，展开双页左右各有 5 mm、上下各有 16 mm 的空间容纳页外标记。

项目负责人 `/root/p15`，目录 `fold-allowance--2a9598--p15`。导出入口为 `booklet.py`，折手与单位换算在 `geometry.py`，演示工单在 `example/`，核查脚本与结果分别位于 `scripts/` 和 `evidence/`。
