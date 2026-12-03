# 交印凭单 · Press Witness

印厂收件员拿到一个 PDF 和印单后，可以逐页核对成品尺寸、出血和专色，并把问题定位给制作方。交印凭单在本机读取 PDF，生成带页号、对象号和分版像素的交接清单。控制页的两张专色版分别承印哪块图形，可以从演示图直接核对。[嵌入图像与渐变的 V3 分版预览](demo/v3/image-pattern/page-0001/proof.png)

## 跑一单

需要 Python 3.11+、pikepdf、Pillow、Ghostscript（gs）。Debian 的发行包为 python3-pikepdf、python3-pil、ghostscript。另可用虚拟环境执行 pip install -r requirements.txt 并单独安装 Ghostscript。复核脚本 tools/v0.py 和 tools/verify_paint.py 分别使用 Poppler 的 pdfinfo、pdfimages。当前环境用 /usr/bin/python3；以下 python3 应指向已装依赖的解释器。

```sh
python3 witness.py samples/control/two-inks.pdf samples/control/job.json --out receipt
python3 witness.py samples/openprinting/a4-portrait-vector-color.pdf samples/openprinting/job.json --out real-receipt
python3 tools/verify.py
```

控制页返回 0。真实投件按该工作单退回，第二条命令返回 1。--out 选一个尚不存在的目录，父目录应已存在。每张表单只接收一个 PDF，页号从 1 开始。用 --pages 1,3 指定渲染页，默认 all。--pages none 只做对象检查。未渲染页在报告中保留 unknown。--dpi 可从 36 到 300，验收基准 72 DPI。

工作单 pages 为整份页数，trim_mm 为阅读方向下的宽、高，bleed_mm 为四边各自最小出血，tolerance_mm 只用于成品尺寸匹配。allowed_spots 为允许的专色名，区分大小写，允许某页完全用不到其中某色。工作单示例见 samples/control/job.json。

## 读取结果

| 交付物 | 交接用途 |
| --- | --- |
| handoff.txt | 查看 HOLD、REVIEW 或 PASS (subset) 与失败/未知的逐项原因 |
| receipt.json | 核查输入哈希、工作单、规则范围、页对象、印刷配置和单规则证据 |
| paint-sources.csv | 按页查找图像、彩色平铺图案、渐变与透明组的作用域、对象号和源色空间，保留未知路径 |
| inks.csv | 按页对照专色许可、资源声明、分版文件、有墨像素与零着墨情况 |
| page-0001/proof.png | 缩小的单版预览，深色表示着墨 |
| page-0001/plate(墨色).tif | 原生 8 位单版，255 纸白，0 满墨；验收使用此图 |
| page-0001/renderer.log | 复查 Ghostscript 输出；plate.tif 为设备生成的 CMYK 合成图 |

OpenPrinting 的真实 A4 单页缺少 PDF/X XMP、输出意图、显式成品框和显式出血框。页 1 对象 2 0 R 的 MediaBox 为 596×842 pt，其余几种框依 PDF 的默认链得到相同坐标。4 个字体具有嵌入程序，和独立 pdffonts 的对象号 9、11、12、14 一致。V3 识别 8 0 R 的 360×360 单通道 1 位图、25 0 R 的 384×448 RGB 8 位图，以及 7 0 R 的 DeviceRGB 轴向渐变。两个图像对象独立通过 Poppler 核对。Ghostscript 实际输出的 K、C、M、Y 四版分别着墨 27,760、113,866、90,441、110,229 像素。本单仍因四项文档和页框要求退回。[真实收件结果](demo/v3/openprinting/handoff.txt) · [绘制来源 CSV](demo/v3/openprinting/paint-sources.csv) · [分版实测](demo/v3/openprinting/inks.csv)

控制页在页 /Marks Form 中声明 Amber 和 Violet。四个色块从左到右为纯 Amber、纯 Violet、两者套印、DeviceN 50%/25% 混墨。控制页指定 FOGRA39，旋转版另配 rotated-job.json。[控制页 PDF](samples/control/two-inks.pdf) · [逐页分版与对象证据](demo/two-inks/receipt.json) · [专色大小写故障](demo/case-split/handoff.txt)

### V3 图像与图案的专色控制页

`python3 witness.py samples/paint/image-pattern.pdf samples/paint/job.json --out paint-receipt` 会导出两个专色。Image/Ruby 对应左侧 2×2 样本图，有墨 1,200 像素。Shade Violet 来自“平铺图案 → 渐变图案 → 轴向渐变”，有墨 3,200 像素。改用同目录 hold-job.json，图像用墨超出工作单，静态来源和实际分版均退回。使用 masked.pdf 则会在 CSV 中看到显式图像蒙版的待复核路径。[控制页](samples/paint/image-pattern.pdf) · [对象追踪](demo/v3/image-pattern/paint-sources.csv) · [实测像素](evidence/v3/paint.txt) · [蒙版边界](demo/v3/masked/paint-sources.csv)

## 检查范围

这是车间收件子集。PASS (subset) 表示该工作单范围的 11 个规则均有证据通过。ISO 15930-7 全项符合性、实体印机输出和色差留待独立验证。未运行或不支持的检查使用 unknown，任何失败导致 HOLD，其次为 REVIEW。

- PDF/X-4 XMP 检查命名空间中的元素或属性，并记录传统 Info 字典声明。输出意图检查唯一 GTS_PDFX、条件名、CMYK 打印设备 ICC 头、尺寸、通道数与摘要。范围限这类印单，其他 PDF/X 输出条件可另行核实。
- /MediaBox、/CropBox、/Resources、/Rotate 按页树查找。/TrimBox 和 /BleedBox 要求页内显式存在，记录缺省链及矩形关系。/UserUnit 和旋转参与成品毫米换算，出血边距以未旋转页面的左下右上排列。显式出血框不能证明图像延伸到框边。
- 检查页面及已实际调用 Form 作用域中的已声明字体，含 Type0 下级字体程序，未嵌入则失败。Type3、内联图像、显式蒙版、未着色平铺图案、注释外观等未覆盖路径在相应状态中标明；未检查字体内部字形可用性。未调用的 Form 资源不计入本页静态清单。
- V3 跟踪已调用的图像 XObject、着色平铺图案和轴向/径向渐变，记录分辨率、位深、色空间声明、专色与替代空间及嵌套作用域。透明组记录其声明的混合色空间。PDF 色源和页级输出版可交叉复核。TIFF 计数为整页，图像与渐变各自的设备贡献需要独立控制实验。渐变函数、遮罩像素、图像样本及透明混合均未做对象级逐像素模拟。
- Separation、DeviceN 中的专色资源逐项记录名称、对象引用和作用域。cs/CS 选择指令另附，只有实际 TIFF 单版的非白像素才列为着墨。超出已知渲染格式或出现渲染器警告时标记 unknown。Ghostscript 可将极多专色折合到过程色，具体情况查看设备诊断。复合 RGB 或 CMYK 预览不能替代单版像素验收。
- 退出码 0 为子集通过，1 为需处理或复核，2 为不可打开/加密/损坏、工作单或目标路径错误，3 为缺少核心解析器。缺少 gs 或 Pillow 仍可读取对象并输出报告，分版为 unknown。无密钥模式处理加密输入时打印错误，无法取得逐页证据。输出目录写入完成后整体移入，已有结果不覆盖。

## 从原始样本重放

```sh
python3 tools/v0.py
python3 tools/make_controls.py
python3 tools/paint_control.py
python3 tools/verify.py
python3 tools/verify_names.py
python3 tools/verify_paint.py
sha256sum -c evidence/v3/SHA256SUMS
```

验证脚本在临时目录逐单运行 CLI，断言对象规则、异常退出、选页、缺失依赖、单墨块/混色/叠印每张版的像素。接受 ±1 灰阶量化误差。PDF 生成物字节与 pikepdf、libqpdf 版本有关，指纹以所列版本为准。可直接使用随附的固定 PDF，无须重建。[V0 实验与原始结果](evidence/v0/plan.md) · [V1 实际命令输出](evidence/v1/verification.txt) · [版本](evidence/v1/versions.txt) · [迭代记录](ITERATIONS.md)

## 需求与参照

| 阅读与核查 | 落地选择 | 差距 |
| --- | --- | --- |
| OpenPrinting 用真实矢量尺、字形及 CIE 色度图测试打印；实际读了上游 README，并用 pdfinfo、pdffonts 和 tiffsep 跑过原文件 | 保留未经加工的实际投件和零出血真相 | 当前仅一份公开实样；其他制版软件需扩充验证 |
| Ghent PDF Output Suite 5 的 ReadMes 将套印等因素拆为可视觉对照的补丁，ALL_X4 参考包为六页 | 自绘能独立验真的两张专色版、四种色块 | 未执行 GWG 全套认证及实体打样 |
| Ghostscript Devices 的 tiffsep 章描述合成 CMYK、单版、专色发现及设备色数限制 | 原始 TIFF 与对象清单并存，像素阈值及渲染器版本可复查 | 单一解释器不能代表所有 RIP；适用渲染条件记录在报告中 |
| qpdf manual 的 --check 章节明确语法检查的边界 | libqpdf 对象结构与具体车间规则分别记录 | 文件语法有效仍需要专门 PDF/X 验证、字形与 ICC 质量审查 |

[OpenPrinting 项目及用途](https://github.com/OpenPrinting/sample-files) · [GWG 套件](https://gwg.org/resources/ghent-pdf-output-suite/) · [Ghostscript tiffsep 原文](https://github.com/ArtifexSoftware/ghostpdl/blob/master/doc/src/Devices.rst) · [qpdf CLI 手册](https://github.com/qpdf/qpdf/blob/main/manual/cli.rst)

授权与原样本、底层色彩配置、第三方图形的归属见 [素材与许可](samples/SOURCES.md)。根目录 LICENSE 适用于原创代码、印单与控制标记。

### V2 设备墨名复核

`python3 tools/verify_names.py` 实际生成八种许可墨名组合，核对原始文件定位、UTF-8 逻辑名、原始字节、CSV 和重开后像素。PNG 使用解码后的可打印墨名，完整名称及字节以 JSON 为准。Ghostscript 将斜杠、非 ASCII 与百分号转义，必须只还原一次。无法确定字节编码的油墨身份列为 unknown。[实测对照](evidence/v2/names.txt)
