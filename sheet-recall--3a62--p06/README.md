# 卡纸后的那一张 · Sheet Recall

一张印坏的纸可能跨越四个相距很远的页码。给本工具一个印次和损坏的 PDF 页位置，即可取得这些纸原先的正反面，以及写明帖号、嵌套层数、左右页和回插顺序的工单。适合桌面双面打印和小型装订台。

**试读**　[补印工单](demo/repair/ticket.pdf) · [四面补印件](demo/repair/repair.pdf) · [完整印件](demo/run/press.pdf) · [阅读顺序原稿](demo/field-ledger.pdf)

## 补一次纸

在本目录运行。Python 3.12 已验证。干净环境可用 `python -m pip install -r requirements.txt` 安装依赖。

```sh
python recall.py recall demo/run --pages 1,2,8,13,2 --source demo/field-ledger.pdf --out my-repair
```

13 页的《Mill Creek》原稿分两帖，每帖两张。第 1、2、8 页在同一张，第 13 页在另一张。命令输出 2 张纸共 4 个面，原印件共 4 张纸。下表的左右方向都从该面正视。

| 补印 PDF 面 | 原印件面 | 回插位置（从外向内） | 正面左／右 | 背面左／右 |
| --- | --- | --- | --- | --- |
| 1、2 | 1、2 | 第 1 帖第 1 张，共 2 张 | 8／1 | 2／7 |
| 3、4 | 7、8 | 第 2 帖第 2 张，共 2 张 | PAD／11 | 12／13 |

第 13 页是作者刻意留白的 PDF 页面，仍可按 13 查找。PAD 是装订补白，没有逻辑页码。`my-repair/repair.pdf` 按原尺寸打印，样例纸型 US Letter 横向，双面短边翻转，每面一页，关闭驱动的二次小册子排版与跳过空白页。按 `my-repair/ticket.pdf` 检查四个位置，沿竖向中线对折，放回相应层。机型和纸张定位由工作室试打一张确认。完整 SHA-256 和输入页位于同目录的 `ticket.json`。

## 建立可追溯印次

```sh
python recall.py freeze demo/field-ledger.pdf --job "MILL CREEK 03" --signature-pages 8 --last compact --out my-run
python recall.py recall my-run --pages 8,10-12 --out second-repair
```

首次生产使用 `my-run/press.pdf`。保存整个 `my-run/`，其中 `recipe.json` 封存原稿和印件的 SHA-256、用纸尺寸、末帖策略及每张纸的正反位置。后续补印只从封存的 `press.pdf` 取面。原稿可离线归档，传 `--source` 时额外核对原稿字节。版次改动后，用获准的新原稿建立新印次，再按下节比较旧、新两套印件。

- 页号为 PDF 文件中从 1 起算的位置。封面、罗马页码和故意空页都占位置。逗号分组，短横线为闭区间，重叠与重复均去重。
- 左装、每面并排两页、折线居中、无遮挡的等大竖页。印张由两页原尺寸拼成横纸。`--signature-pages` 可取 4 至 256 的 4 的倍数，默认 16。`--last compact` 将末帖补到最近的 4 页，`full` 补到整帖。
- 保留可见裁切尺寸和常规页面旋转。新冻结的印件依据标注 Print、Hidden 与 NoView 标志选择纸面外观；有打印标志的识别类型及表单可固化，仅屏幕显示和隐藏的标注剔除。对于带可选内容条件、弹窗或未知类型等无法可靠处理的可打印标注，先按提示在创作程序的打印配置下拼合。首次排版不提供爬移、出血、专色打样、PDF/X 合规验证，也不导入其他拼版软件生成的印次。数字签名和交互功能不属于纸面内容。
- 每次用新的输出目录。示例 `--pages 14` 将报告 `outside ascending PDF positions 1..13`；误放其他版的印件会报告 `press.pdf checksum mismatch`。两种错误均在输出前终止。校验值用于识别意外换版或损坏，不构成签名认证。

## 修订版已经改页或插页

若手边是旧印次的成品，先用 `freeze` 冻结获准的新稿，然后将旧印次放在命令的第一个位置。工具按**帖号、从外向内的张序、正反两面**比对两个印件。此功能需要系统命令 `gs`，已用 Ghostscript 10.05.1 验证。

```sh
python recall.py edition demo/run demo/revision/run --out my-edition-change
```

随附案例在原稿第 3 页插入一张勘补页，13 页变为 14 页。虽然两本书都是两帖四张，各张的印刷内容都发生变化。工单要求撤下四张、打印新版四张。对单页改字的测试只需换一张；仅修改 PDF 元数据时可全部保留。[实际换版工单](demo/revision/change/ticket.pdf) · [新版印件](demo/revision/change/repair.pdf) · [双面摘要和回插操作清单](demo/revision/change/ticket.json)

| 工单操作 | 在装订台的动作 |
| --- | --- |
| KEEP | 保留原张。JSON 列出所有位置，纸工单省去这些位置。 |
| REPLACE | 取出该层旧张，将工单指定的两面印在同一张新纸上，折好后放回。 |
| ADD | 按新帖／层号加入新纸。 |
| WITHDRAW | 从旧书撤下该张。仅撤纸或全数保留时，目录中只有工单。 |

纸张尺寸或额定帖容量改动时，工单改为全册重做，列出旧纸撤下与新书重组数量。若纸色、克重或工艺改变，应按新的生产条件整册处理；PDF 只记录页面几何。工单同时记录两套印件的身份和纸张尺寸。

比较前分别核对配方与原印件字节身份；对每个原印件的所有面，用 Ghostscript 打印模式生成 RGB8 纸样，对同一位置的两面逐一比较带尺寸的 SHA-256。默认 300 dpi，也可指定 `--dpi 150` 或 `--dpi 600`。报告中的“相同”以当次分辨率、颜色模式、渲染器和当前字体为界。极细的亚像素差异、专色分色及实际走纸偏移需另外打样。补印 PDF 从新版实际印面抽取，保留矢量文字与图形；抽取后的文件再按相同设置验证，全册输出可直接核对 PDF 字节。以前冻结的印件按已印内容回收；如需纠正旧印件已固化的屏幕标注，建立新印次后使用换版流程。

## 重演与验证

```sh
python evidence/v0_fold.py
python -B -m unittest -v
python demo.py reprinted-demo
python revision_demo.py revision-replay
```

`demo.py` 从头绘制原创试样再通过实际入口冻结和补印。两个演示都使用新的输出目录。[独立评审与回应](REVIEW.md) · [验证和迭代记录](ITERATIONS.md) · [来源、对标与使用方式](REFERENCES.md)

![从补印 PDF 实际渲染的首页](demo/front-preview.png)

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
