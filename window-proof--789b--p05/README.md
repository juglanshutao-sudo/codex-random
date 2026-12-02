# Window Proof · DICOM 灰阶核验

给影像档案与显示软件开发者的离线 CLI。把一个无个人信息的合成单色 DICOM 渲染成 8 位 PNG，用坐标追查某个像素从存储字到灰度码的每一步。用于显示管线开发和复现，非诊断用途。

![导出样例，上段连续斜坡，中段阶梯，下段为接近窗中心的图形](evidence/demo/image.png)

## 从合成样本开始

需 Python 3.10+、NumPy、pydicom 3.x、Pillow 和 Bash。本环境可直接运行。其他环境先执行 `python -m pip install -r requirements.txt`。入口会优先使用当前 Python 包，在本实验机上还可读取 3D Slicer 附带的 pydicom。

```bash
bash run.sh sample my-phantom.dcm
bash run.sh render my-phantom.dcm normal --at 127,0 --at 128,78
bash run.sh render my-phantom.dcm threshold --preset 1 --at 128,78
bash run.sh render my-phantom.dcm sigmoid --window 0 40 --function SIGMOID
bash verify.sh
```

输出位置必须是新目录，父目录须已存在。样本命令也会保护已有文件。坐标按从零起算的列、行输入，可以重复传入。省略时追踪左上、中心、右下三个位置。窗预设从 0 开始，默认取首对 WC/WW；文件缺窗时手工给出中心和宽度。

| 产物 | 如何核对 |
| --- | --- |
| image.png | 原有行列排列，8 位灰度，与原像素逐点对应 |
| trace.csv | 输入坐标、Pixel Data 值内字节偏移、完整无符号十六进制存储字、解释后的存储值、模态值、归一化 VOI、灰度和 padding 标志 |
| ramp.csv / ramp.png | 按可表示存储值从小到大均匀抽样至多 257 个整数，列一一对应。斜坡覆盖完整码域，即使样本没用到极值 |
| report.json | 文件内容 SHA-256、传输语法、尺寸、参数与预设、极性、灰度范围、量化规则、各产物哈希，避免只记下文件名 |

读 [演示追踪](evidence/demo/trace.csv) 可见 (127,0) 在像素值域内偏移 254 字节，原字 0xaff7。掩掉无关高位后得到 12 位补码 −9，乘 0.5 再加 −32 得 −36.5，默认窗映射到 0.464809…，最终灰度 119。

## 算法与承诺范围

从 Part 10 的原生小端隐式或显式 VR 文件读取，支持单帧 MONOCHROME1/2、8 或 16 位分配、右对齐存储位、无符号或有符号整数。符号扩展之后才做线性模态变换。支持 LINEAR（包括宽 1 的阈值情形）、LINEAR_EXACT 和 SIGMOID、分数中心/宽度及负斜率。MONOCHROME1 在量化前取反。量化对非负码执行半值向上取整。Padding 保留其映射码，在坐标追踪中标记。

只承诺窗函数核验。存在并列 VOI LUT 时报告其存在，并选择指定的窗。仅提供表时，必须明确指定手工窗才能核验手工变换。模态表、呈现状态变换、共享/逐帧功能组、压缩编码、彩色和多帧输入超出范围。图像按像素矩阵导出；没有 GSDF 校准、空间重采样或 overlays。16 MiB 输入上限与 4,194,304 像素上限适合小型测试模体。程序仅输出与变换有关的字段，原图可能包含烧录信息，仅输入自制无个人信息样本。样本是灰阶机制测试文件，未做完整 IOD 合规认证。

## 依据、参照与取舍

2021 年 1 月，ITK 论坛的一位开发者需要定位斜率、截距和数组范围的差异。后续交流表明读取方法影响结果。这是提供逐层数值和确定输入样本的具体场景。DICOM 的半单位偏移和阈值定义给出了可手算的边界。[需求讨论](https://discourse.itk.org/t/simpleitk-doesnt-seem-to-apply-rescale-intercept-slop/3768) · [DICOM PS3.3 C.11.2](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.11.2.html)

| 已查阅参照（2026-12-01） | 可比较的机制及差距 |
| --- | --- |
| [pydicom 3.0.2 apply_windowing](https://pydicom.github.io/pydicom/stable/reference/generated/pydicom.pixels.processing.apply_windowing.html) | 按索引选窗，要求先做 modality rescale。把其浮点输出按理论模态域归一化，作为独立的逐像素数值基线；本工具另存原字、字节偏移和显示量化。pydicom 还能处理更多编码和变换。 |
| [DCMTK 3.6.8 dcm2pnm](https://github.com/DCMTK/dcmtk/blob/DCMTK-3.6.8/dcmimage/docs/dcm2pnm.man) | 对整幅输出提供窗、VOI LUT、重采样与 PGM/PNG 选项。其 +Wi 依据文件选择窗，+Wl 依据文件选择表。本工具固定空间尺寸，另给出逐点轨迹，目前仅核验窗。 |
| [Cornerstone 的 Modality/VOI LUT](https://docs.cornerstonejs.org/advanced/modality-lut-and-voi-lut.html) | 把存储到呈现的变换带入交互式阅片，支持线性/非线性 VOI。这里集中解决离线回归证据和中间数值导出，没有实现视口交互。 |

## 验收、证据与所有者

一次命令重新生成样本、启动多个真正的 CLI 子进程，重开 PNG/CSV/JSON，逐像素与 pydicom 的解码、模态和 VOI 实现比对，检查越界、错误文件及已有输出保护。输入与程序源码分别以哈希绑定；V1 的测试环境和原始输出见 [运行记录](evidence/v1-run.txt)，试验过程与当前限制见 [迭代记录](evidence/iterations.md)。验收目标是支持域内精确量化、错误有解释、产物可重开。软件与样本由 P05 负责人 /root/p05 创建，源码和自制样本按 [MIT](LICENSE) 提供；参考文档仅作链接。运行库 pydicom 使用 MIT、NumPy 使用 BSD-3-Clause、Pillow 使用 MIT-CMU，各自版权随其分发包保留。

目录 `window-proof--789b--p05`。独立评审由批次另行组织。

## 对比两个预设的实际影响

`bash run.sh render examples/phantom.dcm compare --preset 0 --compare-preset 2` 会把每种实际出现的存储码、像素数、两次灰度和有符号差值导出为 comparison.csv。两次映射保持同一窗函数、模态与极性，可按像素数加权检查变暗或变亮的区域。[样本差异表](evidence/v3/comparison.csv)

线性窗按十进制参数建立精确的有理仿射映射，最多计算 65,536 个码位，用整数在极性变换后执行半值向上取整。SIGMOID 使用浮点指数。新增测试分别重开两个极性在半灰阶两侧和正中的实际 PNG。[验证记录](evidence/v3/verify.txt)

[查看独立审查、修订和复验记录](REVIEW.md)
