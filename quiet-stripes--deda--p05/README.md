# 条纹留白尺

在出标签 PNG 样稿后，沿指定水平线读取 EAN-13 条纹。每行独立核查条码号码、三个护栏、各段编码、校验位及静区。CLI 的缺额以整像素表示，可用于调整版面。只对实际选择的扫描线出结论。

## 使用

以下命令使用 Pillow 13.0.0，该版本要求 Python 3.11 或更新版。在本目录执行以下命令。

```sh
python -m pip install Pillow==13.0.0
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

输入为单帧、暗条亮底、正向水平读的单个 EAN-13 主符号 PNG。透明像素按白纸合成。X 至少 1.5 px；强透视、弯曲、反向、旋转、渐变底和严重污损的容错能力有限。逐行对比度小于 24 个灰阶时返回 low_contrast。逐行阈值以像素灰阶为单位，不量化反射率、整条高度、实际毫米尺寸，不能给出 ISO/IEC 15416 评级。样稿来自数字导出，未采集打印机或零售扫描枪的实物测量。选一行也可核查，结果只对该行有效。

- [立项、需求和参照](docs/design.md)
- [样图与依赖出处](docs/sources.md)
- [V0 原始游程](evidence/v0.json)、[V1 运行记录](evidence/v1-tests.txt)、[实际 CLI 输出](evidence/demo.txt)及[V1 同次 JSON](evidence/scuff.json)
- [独立 ZBar 全图解码记录](evidence/zbar.json)。安装系统 libzbar 后执行 `python tools/oracle.py samples/*.png`。可选的自制样稿重建依赖 ReportLab 与 pdftoppm，执行 `python tools/make_proofs.py`。

## 低分辨率网格（V2）

当实测 X 小于 2 px 时，程序利用每一次暗亮跳变的位置，要求所有跳变均能落在同一连续网格的半像素量化区间内。只有产生唯一模组序列的可行解才进入号码核查。grid_fit 给出可行节距范围及选用的连续起点与节距。能找到护栏候选但无法可靠拟合窄格时，以 resolution_uncertain 提醒重新高分辨率导出；已有可靠网格时仍能单独报告真实校验错误。实测码身除以 95 仍作为留白的报告单位。

独立评审的 80 张平移挑战覆盖 X=1.50、1.51、1.60、1.75，各 20 个相位。对同一生成器，V1 读对 60 张，V2 读对 80 张。[修复前](evidence/v2-before.txt)、[修复后](evidence/v2-after.txt)、[解码器差异](evidence/v2-decoder.patch)、[11 项回归](evidence/v2-tests.txt)。

## 格内污损（V3）

对于已经解出号码、X≥4 px 的扫描行，再逐像素检查模组内部。真实暗亮交界的两边各留 1 px 容差；同色相邻模组间没有墨色跳变，因此也检查其交界。interior.tested_by_module 记录每格核查的像素数；anomalies 给出每处额外墨点或缺墨的像素半开区间及模组半开区间。低分辨率行在这里记为 undersampled，格内检查不作结论。严重污损可能先破坏定位或使多个中心出错，因而只能得到 no_grid、段错误等诊断。未选高度、容差带内和未越过灰阶阈值的细节不计入此检查。

```sh
python stripecheck.py samples/offcenter.png --rows 150,174,200 --json offcenter-report.json
```

本例的三个中心序列和 ZBar 号码一致。中间行的模组 21 缺墨两像素，模组 32 多墨一像素，另两行正常；程序退出 1。样图由 288 dpi PDF 栅格化后添加已知尺寸的缺陷。此项检测补充了电子样稿在可读码时对可见缺陷的定位，未使用光学仪器所需的孔径或反射率校准。[V2 同图输出](evidence/v3-before.txt)、[V3 同图输出](evidence/v3-after.txt)、[解码器差异](evidence/v3-decoder.patch)、[14 项回归](evidence/v3-tests.txt)。

从项目根目录运行下面的命令，可在临时副本依次还原 V2、V1。第一条补丁只逆用一次；还原后的文件位于输出的目录。[复现与余留问题](docs/iterations.md)

```sh
stage_dir=$(mktemp -d)
cp stripecheck.py "$stage_dir/"
patch -R "$stage_dir/stripecheck.py" < evidence/v3-decoder.patch
cp "$stage_dir/stripecheck.py" "$stage_dir/stripecheck-v2.py"
patch -R "$stage_dir/stripecheck.py" < evidence/v2-decoder.patch
mv "$stage_dir/stripecheck.py" "$stage_dir/stripecheck-v1.py"
echo "$stage_dir"
```

## 许可范围

本版本的原创源码未附单独的开源许可证。样图、外部图像及第三方依赖的许可分别记录在[材料来源](docs/sources.md)。

## 独立验收

复验源码为 `66d47896410d`，项目树为 `6767398e1cb8`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P05/)。
