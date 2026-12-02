# UFO 字体源组件闭包

把 UFO 3 源文件中的几个字形交给另一位设计师时，连同它们实际引用的部件一起交付。选定图层和字形名后，工具输出依赖证书，并生成一个可在字体编辑器继续修改的单层 UFO。证书可以回答“谁用了这个部件”“同样的部件放了几次”和“缺件发生在哪条依赖链上”。

**项目** P06 · C 类工具 · 负责人 `/root/p06` · 目录 `ufo-dependencies--bcb7c28963--p06/`。

## 运行一个交接

使用 Python 3.10+ 及 fontTools 的 UFO 支持。已安装依赖的环境可直接运行以下命令；新环境先执行 `python -m pip install -r requirements.txt`。示例在临时目录生成原创字形，无需下载字体。

```bash
work=$(mktemp -d)
python demo.py "$work/Quarry.ufo"
python ufo_deps.py layers "$work/Quarry.ufo"
python ufo_deps.py trace "$work/Quarry.ufo" badge
python ufo_deps.py pack "$work/Quarry.ufo" badge --output "$work/Badge.ufo" > "$work/handoff.json"
python ufo_deps.py trace "$work/Badge.ufo" badge
```

在支持 UFO 3 的编辑器打开 `Badge.ufo`。默认层有五个字形。`badge` 放置两次 `Aacute` 和一次 `Agrave`，重音字共用 `A` 和 `tick`。复合字仍有七个独立组件实例，保留镜像和位移。可选图像随 `tick` 复制。重复运行 `pack` 时请为新交付指定新目录。

处理自己的文件时，用图层名选择设计版本，以空格分隔多个根字形。省略 `--layer` 会选取映射到 `glyphs` 目录的图层。示例将默认层命名为 `Ink`。检查另一层的两个目标可以同时看到缺件和循环。

```bash
python ufo_deps.py trace "$work/Quarry.ufo" badge loopA --layer Pencil
```

示例返回退出码 1，指出 `badge → Aacute → tick` 和 `loopA → loopB → loopA`。修正 Pencil 图层中的引用或选用正确图层后，重新执行同一条命令。

## 证书与导出范围

| 项目 | 含义 |
|---|---|
| `layer`、`layer_directory` | 实际使用的源图层名与目录 |
| `roots`、`glyphs` | 去重根字形、每个可读且可达的 GLIF、原文件名及 SHA-256 |
| `components`、`incoming_occurrences` | 每次实例的基字、六个仿射系数和可选标识；该字被引用的总次数 |
| `via` | 一条从选中根到当前字形的最短路径上的父节点；根为 null |
| `closed`、`issues` | 可达引用和图像是否齐全，发现问题时给出路径及诊断 |
| `verified` | 写好的子集经 UFOReader 重开后的字形、图像数和输出层名 |

`trace` 与 `pack` 都把 JSON 写到标准输出。退出码 0 表示成功，1 表示所选依赖不完整，2 表示源结构、命令或目标目录有误。子集包含所选层的原始 GLIF 字节、标准图像以及已有的 `fontinfo.plist`，并把字形放入新 UFO 的 `public.default` 层。目录里的未选字形、其他层、字距组、排版功能和插件级全局资源均超出组件交接范围。字形自身的私有 lib 原样保存，插件自定义的外部引用需要由该插件解释。输入支持目录型 UFO3。路径名须能作为单个可移植的文件或目录名使用。

## 实现与验收

读取 `layercontents.plist` 和 `contents.plist` 的实际名称映射。在所选图层用广度优先遍历查找根到可达节点的最短见证，解析每个 GLIF 一次。逐次记录边能保留重复放置与矩阵；迭代式深度优先遍历以当前栈识别回边，使共享子图不会被误报为环。核心遍历对可达节点和边为线性时间，输出的诊断路径另计；内存包含所选原始字形及图像。图像检查 PNG 签名、块长度/顺序的基本条件及 CRC。导出使用同盘暂存目录，重开后逐项比对 GLIF、组件边和图像内容，最后发布到新路径。

```bash
python test_ufo_deps.py
# 安装了 DejaVu Sans 的 Linux 系统上可复验真实字形
python check_font.py /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf 1EA4 1EB3 00C1
```

| 阶段 | 实际操作与证据 |
|---|---|
| V0 选题 | 原广播 WAV 方案与同时段的 runfold 重合，编译后字体比较又接近登记 152。最终选择 UFO 设计源的局部交接。难点是层内引用、共享节点和可继续编辑的输出。 |
| V1 核心 | 原创双层样本导出五个字形、七次组件放置、一张图像。坏层同时给出缺件和循环；见 [成功证书](evidence/demo-trace.json) 和 [问题证书](evidence/problem-trace.json)。 |
| V2 验证与修正 | 用独立的 UFOReader 读回轮廓时发现测试传空 glyphObject 会跳过轮廓，改用接收对象重新检查 A 的两个轮廓。检验图片时发现初版示例的 IDAT 校验错误，替换为有效注册十字图并加入 CRC 回归。另验证 1,100 层深链、错误字体信息回滚、重复组件、非有限矩阵及越界路径。14 项通过。见 [测试记录](evidence/test-run.txt)。 |
| 真实字形对照 | 用 DejaVu Sans 三个字符，经 fontTools 的 UFOWriter 临时转换出 UFO 源；从 TrueType glyf 独立计算预期闭包，与导出中的 11 个字形完全一致。三个根在源 UFO 和输出 UFO 展开后的绘图指令逐条相同。见 [对照记录](evidence/dejavu.json)。 |

运行记录使用 Python 3.12.14、fontTools 4.61.1。DejaVu 的字体文件摘要在对照记录中；本项目只分发原创样本生成器。验证涵盖文件格式重开和几何对照，尚未实际操作商业字体编辑器。

## 需求与参照

- RoboFont 的删字流程指出删除基字可能留下组件引用，重音字又正是常用组件构造的情境。工具把源工程中允许存在的缺件转化为可定位的交接阻塞。[RoboFont 字形增删](https://robofont.com/documentation/how-tos/adding-and-removing-glyphs/)
- FontParts 的层 API 以 Aacute 与 Aring 共享 A 说明基字的反向索引。证书保留每条入边的来源和次数，既能追溯父字形，也保留设计中同一组件的多个实例。[FontParts Layer](https://fontparts.robotools.dev/en/latest/objectref/objects/layer.html)
- fontTools 的 GLIF 读写接口可按原文件读取 GLIF 并独立抽取组件关系。导出前使用 PointPen 取得矩阵，输出后使用 UFOReader 的组件读取器做交叉检查。[fontTools glifLib](https://fonttools.readthedocs.io/en/latest/ufoLib/glifLib.html) · [UFOReader](https://fonttools.readthedocs.io/en/latest/ufoLib/index.html)
- UFO3 规定 GLIF 组件可递归引用本层字形，禁止环；层名及文件名都要从清单解析。实现据此决定图层、循环语义及导出文件名。[GLIF 组件](https://unifiedfontobject.org/versions/ufo3/glyphs/glif/) · [图层清单](https://unifiedfontobject.org/versions/ufo3/layercontents.plist/) · [字形映射](https://unifiedfontobject.org/versions/ufo3/glyphs/contents.plist/)
