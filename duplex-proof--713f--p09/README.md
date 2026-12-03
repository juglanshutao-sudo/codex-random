# 双面试印台 · Duplex Proof

用一张 A4 校准页量出打印机的背面走纸偏移，再输出适用于同一进纸设置的卡牌。可以直接打开两页 PDF 打印。牌尺寸为 62 × 84 mm，每张纸九格，正面细裁线之间留 3 mm。

**立即试印**　[长边校准页](demo/calibration-long/targets.pdf) · [长边七张牌](demo/print-long/cards.pdf) · [短边校准页](demo/calibration-short/targets.pdf) · [短边七张牌](demo/print-short/cards.pdf)  
**查看校正效果**　[模拟进纸的透视叠图](demo/compensated-long/overlay.pdf) · [逐卡坐标与四角误差](demo/compensated-long/report.json) · [可复用校准档样例](demo/bench-profile.json)

## 从第一张纸到可裁卡牌

1. 选定 A4 纵向、100% 实际大小、双面和长边或短边翻转。校准页的两页印在同一张纸上。量正面标为 100 mm 的线段；长度有误时调好纸型和缩放再测。
2. 正面朝自己逆光观察。A、B、C、D 四角分别有一至四圈，背面有点和环。角号的圈数与背面对应；翻边选择错误时应先纠正。用正面十字中心作原点，记录背点相对中心的偏移。向右为正 x，向下为正 y，每短格 1 mm。填写各自观测值，例如向左 0.5 mm、向下 1 mm 写作 `[-0.5, 1]`。
3. 输入纸型、纸张、打印机、纸盒和双面设置作为 `source`。用下方命令拟合。档案记录纸张中心的平移、顺时针角度、每角残差、最大值与 RMS。最大残差超过 0.30 mm 时会标记人工复核，此阈值仅是本工具的检查门槛。
4. 使用同一档案生成验证页，在同一纸张与设置下重新打印并重测。保留每次读数，观察独立进纸之间的变化。验证页的读数记录剩余误差。重新估计全量校准时应重新打印基准页。确认符合自己的裁边容差后打印卡牌 PDF，每对相邻的奇、偶页为同一张纸的正、反，沿正面裁线裁切。
5. 查看 overlay PDF 的前视框线及右侧逐格对应表。黑线是裁后边界，橙虚线是校正前的预测位置，绿线是校正后的刚体预测位置。报告的 `slots` 包含空格和多份牌，各纸页分别编号。打印偏差以本次实际验证页为准。

## 命令

Python 3.10+、ReportLab、Pillow。数字验收额外使用 PyMuPDF。进入此目录运行：

```sh
python3 -m pip install -r requirements.txt
python3 proof.py targets --edge long --out my-targets
# 用实测值及打印机设置填好 my-targets/readings.json
python3 proof.py fit my-targets/readings.json --out my-printer.json
python3 proof.py targets --edge long --profile my-printer.json --out my-verification
python3 proof.py deck examples/deck.json --edge long --profile my-printer.json --out my-cards
```

只想走通示例时可直接拟合 [数字台架读数](examples/bench-long.json)，或者在 `deck` 命令省略 `--profile` 输出未补偿印张。长、短翻边档案分别拟合。更换纸型、驱动缩放、介质或进纸方式后重测。每次运行指定新目录或新校准文件名，原有档案会保留。

## 卡组格式

[原创 Sounding Stations 卡组](examples/deck.json) 的每种牌带唯一 ID、牌面标题、对应背标题、墨色、等深线图案编号及数量。纸面左上角第一格为 1，按行排到 9。模板文字使用可打印 ASCII，牌名按实际字体检查是否放得进图框。单次支持 1–999 张，余格留白。原创矢量卡和角靶可随项目打印。

### 使用自己的 PNG 或 JPEG

[灯塔示例牌组](examples/art-deck.json) 和 [可直接打印的拼版](demo/imported-art/cards.pdf) 展示一张带专属牌背的卡印两份。运行 `python3 proof.py deck examples/art-deck.json --edge long --out my-art`。在卡组 JSON 中为每种卡填写 `id`、`front_image`、`back_image` 和 `copies`，图片路径相对于该 JSON 所在目录解析。两张图的方式无需提供内置模板的标题、颜色和图案字段。也可只给一面图片，另一面保留模板字段。

每一面等比居中放进 62 × 84 mm 裁切框，比例不同时保留白边。约 732 × 992 像素可达 300 dpi。支持 PNG 透明度与 JPEG EXIF 方向，单帧图每面上限 3200 万像素。正面始终有外置裁切线。图片版的 ID 和正背格号保存在工单，不会印进原画。

[成品缩略图](evidence/contact-sheet.jpg) 来自实际导出的页面。原像素、对应角落的颜色及透明背景在 [V3 黑盒回归](evidence/v3-tests.txt) 中经重新渲染验证。

## 如何解释拟合

在正面视角把背面点观察为 q，把正面标靶视作 p。以全纸中心为坐标原点，对四角中心化后用点积和叉积求二维刚体最小二乘旋转，再加中心位移。记拟合变换为 E，翻边反射为 F。背面 PDF 中任意位置 b 变换为 F(E⁻¹(F(b)))。格位按翻边对换，局部画面只接受旋转平移，保留文字的阅读方向。长边反射横坐标，短边反射纵坐标。每角实际读数减拟合结果是剩余误差，可见伸缩、剪切或测量噪声的综合影响；四个读数无法分解这些来源。

## 验收和实物边界

- [V0 原始读数与结果](evidence/v0.txt) 在四角输入中注入 +1.50 mm、−0.70 mm 和 +0.32° 顺时针转角，读数四舍五入到 0.01 mm。
- [V1 数字台架](evidence/v1-tests.txt) 用独立的 MuPDF 读取器将实际输出的背面 PDF 按 1016 dpi 渲染，经独立模拟的刚体进纸后，在像素连通区域中求点心。把这些实际采样值喂给命令行，回开新生成的两面 PDF，核验两种翻边的 7 个专属牌背、2 个空格和每种翻边的 28 个牌框角点。另用四个新验证点读数检验校正方向。最大牌框角误差为 0.00221 mm；验证点最大残差为 0.00302 mm。测量对象是数字渲染，未连接打印机。
- [V2 文件保护回归](evidence/v2-tests.txt) 检查校准档与输入同路径、已有文件、符号链接和并发同名发布。完整复现命令为 `python3 test_proof.py`。另可用 `pdfinfo demo/print-long/cards.pdf` 或 `pdftotext -layout demo/print-short/cards.pdf -` 从第二种引擎查页框与格序。
- 纸张受湿度、缩放、材料伸缩和进纸漂移影响。实物精度、最小可读刻度与打印机可印边距须在用户的纸张上另行验收。0.05 mm 仅是数字台架的通过阈值。本次没有实物试印或独立打印机读数。

[纸面方案比较](docs/design.md) · [需求与参照取舍](docs/research.md)

[独立终验](../_lab/batches/20261202-713f199d/reviews/P09/final.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md) · [示例牌面来源与复生成](docs/art-source/README.md)
