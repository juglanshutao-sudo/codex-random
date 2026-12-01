# 条纹留白尺

在出标签 PNG 样稿后，沿指定水平线读取 EAN-13 条纹。每行独立核查条码号码、三个护栏、各段编码、校验位及静区。CLI 的缺额以整像素表示，可用于调整版面。只对实际选择的扫描线出结论。

## 使用

需要 Python 3.10+、Pillow（本次运行 13.0.0）。在本目录执行以下命令。

```sh
python -m pip install Pillow
python stripecheck.py samples/proof.png
python stripecheck.py samples/scuff.png --rows 42,87,99 --json report.json
python -m json.tool report.json
python -B -m unittest discover -s tests -v
```

第一条核查命令扫描图高约 25%、37.5%、50%、62.5%、75% 的位置。若版式含标题或下方印字，可在图像编辑器里获取条码主体的 y 坐标并用第二条命令指定。示例的 y=87 与另外两行在第 12 模组（从 0 起算）不同；报告给出其中心 x 坐标及灰度。第三条命令可重新打开已导出的完整报告。

正常通过返回 0。有效输入的核查结果需复核或不可读时返回 1。输入、行号或输出路径错误返回 2，诊断在 stderr。JSON 以临时文件原子替换，已有报告会被更新。

|样稿|用法与预期观察|
|---|---|
|samples/proof.png|ReportLab PDF 经 Poppler 栅格化成非整数宽度的条纹，读出 4006381333931。|
|samples/commons.png|外部样图，ZBar 读出 6005809655035；本工具另报左边仅 10X，差 2 px。|
|samples/scuff.png|仅中间高度改变一模组。使用上文三行命令看到局部奇偶错误。|
|samples/disagree.png|上下部分是不同校验正确号码，报告 conflict。|
|samples/checksum.png|末位移植成 0，前十二位计算应为 1；报告 unreadable 与 checksum。|

## 核查账目

坐标均为左上角起算的像素。span 是码身半开像素区间；其宽度除以 95 得到 X。逐行 Otsu 阈值将像素分成暗/亮，通过游程和首尾护栏寻找候选，再实测 95 个中心点。groups 按序列出三个护栏及十二个七模组数字段；左边六段的 L/G 奇偶表给出首位，末位另验模十校验。center_x、center_gray 和 bits 的下标皆为模组号。护栏错误有 guard_errors，数字段有 first 起始模组及实际二进制字。若各行仅有一个有效号码，different_modules 给出与该号码所在行的逐位差异；无法建立网格的行报告 no_grid。相同扫描行出现多个完整有效符号时标出 multiple_symbols。

quiet 给出两侧从码身到最近墨迹或图像边缘的连续亮像素，required 是 EAN-13 主符号的左 11X、右 7X，deficit_px 给出补到目标所需的像素数。遇 image_edge，数值只描述已提供的画布。decoded_counts 只统计护栏、数字、奇偶和校验位均正确的行，静区不足仍可读码。所有选中行一致且各项通过才输出 pass。校验正确的多个号码同时出现于不同行时输出 conflict。

## 范围与复现

输入为单帧、暗条亮底、正向水平读的单个 EAN-13 主符号 PNG。透明像素按白纸合成。X 至少 1.5 px；强透视、弯曲、反向、旋转、渐变底和严重污损的容错能力有限。逐行对比度小于 24 个灰阶时返回 low_contrast。以固定阈值和模组中心抽样，不量化反射率、整条高度、实际毫米尺寸，不能给出 ISO/IEC 15416 评级。样稿来自数字导出，未采集打印机或零售扫描枪的实物测量。选一行也可核查，结果只对该行有效。

- [立项、需求和参照](docs/design.md)
- [样图与依赖出处](docs/sources.md)
- [V0 原始游程](evidence/v0.json)、[V1 运行记录](evidence/v1-tests.txt)、[实际 CLI 输出](evidence/demo.txt)及[同次 JSON](evidence/scuff.json)
- [独立 ZBar 全图解码记录](evidence/zbar.json)。安装系统 libzbar 后执行 `python tools/oracle.py samples/*.png`。可选的自制样稿重建依赖 ReportLab 与 pdftoppm，执行 `python tools/make_proofs.py`。
