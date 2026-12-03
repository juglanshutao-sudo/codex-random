# 页框配准

馆藏发布人员可以把整版扫描的 ALTO 文本行放回裁过边、转过方向的 IIIF Canvas。输入是 Presentation 3 Manifest、实际图像处理记录和本地 ALTO XML。命令输出可重新加载的 Manifest、逐 Canvas 的 AnnotationPage 和逐行诊断。

[示例原图](examples/source.png) · [发布图](examples/display.png) · [在 Canvas 上叠加行框](evidence/overlay.png) · [示例 Manifest](demo/manifest.json) · [诊断](demo/report.json)

## 运行

从项目根目录运行。转换和常规测试仅依赖 Python 3.9 或更新版本的标准库。输出目录须是新路径。

```sh
python -B register.py examples/manifest.json examples/registration.json --out result
python -B -m json.tool result/report.json
python -B -m unittest discover -s tests -v
```

第一条命令会写入 2 条标注，另有 2 条完全在裁框外。打开 `result/report.json`，按每页的 `file` 相对路径打开 AnnotationPage。Manifest 的 `Canvas.annotations` 引用该页声明的绝对 URI。发布时把输出目录的内容放在配准文件的 `base` 所指静态目录，原始 Manifest 的标识符、图像地址仍由发布者管理。附带示例的 URI 以本机 8765 端口为基址，可直接离线读 JSON。若要通过 HTTP 复核，可在本项目根目录自行运行 `python -m http.server 8765 --bind 127.0.0.1`，然后打开 `http://127.0.0.1:8765/demo/manifest.json`。示例的绝对链接指向随附的 demo 目录。上面的 result 命令便于独立比较字节。

```sh
python -B register.py examples/manifest.json examples/unsupported.json --out deferred
```

该例输入 13° 后返回 3，在报告中记录该页待复核，生成的 Manifest 可打开。正常完成返回 0，无法读取整个任务或输出位置已存在返回 2。有待处理的页或行返回 3。正常的部分裁切或完全裁切计入报告，各自保留或跳过，退出状态仍可为 0。

## 准备逐页记录

从制图流程取得真实的源图、裁边、缩放、旋转和贴图记录。两个尺寸相同的源文件也可能有不同内容，页号、文件与处理记录的对应关系由馆员确认。配置顶层包含绝对 `base` 和 `pages` 数组。每条记录的完整示例见 [registration.json](examples/registration.json)。

|字段|填写方式|
|---|---|
|`canvas`、`image`|Manifest 中 Canvas 及单个 painting Image 的绝对 HTTP(S) ID。|
|`alto`、`page`|相对于配置文件的 XML 路径，及该文件的 ALTO Page ID。|
|`unit`、`source`|与 XML Description 匹配的单位，及原扫描图的像素宽高。默认的像素页坐标须与原图一一对应。|
|`px_per_unit`|物理单位须提供两个正有理数，分别表示横纵轴每个 ALTO 单位对应的像素。可写成字符串分数。mm10 的 300 DPI 等比例扫描使用 `["150/127","150/127"]`；inch1200 用 `["1/4","1/4"]`。换算后的页尺寸必须与源图精确相等。|
|`crop`、`resized`|原图像素中的 `[x,y,w,h]`，以及裁框缩放到的整数宽高。省略即全页和原裁框尺寸。|
|`mirror`、`clockwise`|先水平镜像再顺时针旋转。镜像默认为 false，旋转允许 0、90、180、270，默认 0。|
|`paint`|旋转后整图在 Canvas 上的绘制矩形。可省略并读取 painting target。若填写，四项都必须与 Manifest 一致。|

支持 LOC ALTO v2、v3、v4 命名空间的 TextLine 轴对齐矩形。字符按 String、SP、HYP 的文档顺序读取，保留显式间隔、连字符和行粒度；部分裁切行保留原整行转录。XML 没有空格标记时不推断词界。每页须有一个内嵌的 Image painting。动机可使用字符串或字符串数组；程序统计所有含 painting 动机的标注，多图页进入待处理。绘制位置可写为整个 Canvas、带 `#xywh=x,y,w,h` 的 URI，或 SpecificResource 的像素 FragmentSelector。后者的 source 可以是 Canvas URI 或含 id、type 的 Canvas 对象。若 Image 声明宽高，会核对旋转后的像素宽高。配置保留绘制矩形的缩放能力。复杂 Choice、多图拼贴、歪斜、透视修正和声明了旋转的 ALTO 版面须人工复核。

## 坐标和诊断

源行换算为像素后与裁框相交，使用精确分数变换四个边界角点，依次执行裁切、缩放、水平镜像和顺时针旋转，再映射到 painting target。先截取 Canvas 可见部分，再将左上边界向下、右下边界向上取整。所有矩形均用半开边界。标注写入标准的 `supplementing`、`textGranularity`、`TextualBody` 以及带像素 fragment 的 Canvas ID。ID 后缀按 Canvas ID 和 ALTO 行 ID 确定，固定发布基址时不受行顺序或 OCR 文字变化影响。

报告中的 `source_bounds` 表示行超出源图，`partial_crop` 和 `outside_crop` 区分部分与全部裁掉。绘制以后再次检查 `partial_canvas` 与 `outside_canvas`。缺少配准、找不到 Canvas 或 ALTO 页、单位不合、坐标有误、行 ID 重复等在对应页或行的 `reason` 留下原因。查不到对应配准时不会按图像宽高猜测。输出在临时目录构建，完成后整体移入目标位置。

## 验收和输入依据

|核验|已保存的结果|
|---|---|
|既定真值|原行 140,80,60,20；裁框 100,50,400,300；比例 0.5；顺时针 90°。独立像素阵列得到 125,20,10,30。部分裁切、完全裁切和身份样例见 [原始记录](evidence/v0_raw.json)。|
|真实文件读写|原创排版 PNG 经 Tesseract 5.5.0 英文引擎原样导出 [ALTO v3](examples/scan.xml)，含有实际识别词、空白和置信度。配套 Manifest 明示绘制区，发布图由 Pillow 实际裁切、缩放、镜像、旋转生成。两条可见文本的行框分别覆盖 1161 和 1149 个深色像素，全部 2310 个深色像素都位于正确行框内，两处墨迹外接框也与标注完全一致。[逐行测量](evidence/raster_raw.json)|
|边界及异常|10 个测试覆盖 256 组独立栅格交叉核对、两种物理单位、非方形旋转、舍入、越界、重复 ID、缺页、错误转角、XML 失败和链接重开。[测试记录](evidence/test_run.txt) · [待处理报告](evidence/deferred-example/report.json)|

可用 `python -B evidence/v0_probe.py` 重放独立真值。安装 Pillow 后可用 `python -B evidence/check_raster.py` 从交付的 PNG 重算墨迹覆盖并刷新叠加图。可选的 `python -B examples/make_scan.py` 需要 Pillow、Tesseract 及 eng 数据和 DejaVu Serif，会重新生成示例原图、发布图和 ALTO。不同 OCR 或字体版本可能产生不同框，常规测试以随附输入为准。样本采用原创英文试印页；馆方历史扫描、查看器兼容性、完整 XSD 与 JSON-LD 验证均未纳入本地测量。

IIIF 报刊组将 OCR 按页连到 Canvas。Image API 界定裁切、缩放与镜像旋转的顺序。Text Granularity 扩展说明行级转录的属性、上下文及其与 ALTO TextLine 的对应关系。[报刊配方](https://iiif.io/api/cookbook/recipe/0068-newspaper/) · [Image API 3](https://iiif.io/api/image/3.0/#46-order-of-implementation) · [Text Granularity](https://iiif.io/api/extension/text-granularity/) · [LOC ALTO](https://www.loc.gov/standards/alto/)

Glen Robson 的 XSLT 提供比例和 Canvas 参数。本工具加入显式裁边、镜像、旋转、贴图核验及逐行诊断。Mirador Text Overlay 侧重在浏览器中叠加 ALTO/hOCR。Clover 的文本浏览和区域定位可用于发布后的读者端抽查。本项目交付范围是离线制作 AnnotationPage，未实现查看器或搜索服务。[ALTO to Annotations](https://glenrobson.github.io/iiif_stuff/alto2annotations/) · [Mirador Text Overlay](https://github.com/dbmdz/mirador-textoverlay) · [Clover Search](https://clover.iiif.library.northwestern.edu/docs/search)

## 结构化绘制位置复核

两页样例把同一张发布图放到 (20,12) 和 (7,32)。两种绘制位置都使用 Presentation 3 的 `SpecificResource` 和 `FragmentSelector`。转换直接从 Manifest 取绘制位置，配置中无需重填 `paint`。相同的四个 ALTO 行 ID 在两张 Canvas 上分别定位，输出四个互异的可见行标注 ID。带 `refinedBy`、时态或非像素选择器的记录会单列待复核。[Presentation 3 的 Canvas 分段](https://iiif.io/api/presentation/3.0/#53-canvas) · [W3C Media Fragments](https://www.w3.org/TR/media-frags/#naming-space)

```sh
python -B register.py examples/structured/manifest.json examples/structured/registration.json --out placements
python -B evidence/v3_reopen.py
```

第二条是可选的 Pillow 实测。它从随附成品 Manifest 的标识符出发，在本地发布目录中读取两张 AnnotationPage 及其绘制 PNG，然后逐 Canvas 核对标注 ID、行文、墨迹与坐标。两页分别命中 2310 个深色像素，遗漏均为零。原标量输入、单图数组、多图数组的独立评审重放也已归档。尚未运行第三方查看器或公共馆藏实例。[两页成品](evidence/v3-demo/manifest.json) · [逐页坐标](evidence/v3_reopened.json) · [评审脚本重放](evidence/v3_replay.txt) · [17 项测试](evidence/v3_tests.txt)

## 许可证

本项目的原创代码、试印文本、图像和配准记录见 [MIT 许可证](LICENSE)。未捆绑运行时、字体或标准文档；可选重建工具使用各自许可证。Tesseract 使用 Apache-2.0，Pillow 使用 MIT-CMU，DejaVu 字体随原发行版适用其字体许可证。
