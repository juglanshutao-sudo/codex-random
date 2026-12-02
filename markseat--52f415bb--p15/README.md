# 附标落点师 · Markseat

当拉丁字形的顶部锚点缺失时，Markseat 利用同一字体内已有的作者锚点学习落点。设计师查看基字和组合急音符的几何默认位置、模型建议、相似训练字，逐字采纳、修正或跳过，最后取得 feature 源片段、可重新排字的校样字体和复核收据。尝试现成的 [三栏字样](evidence/run/review/sheet.svg)，然后查看 [q 的修正如何进入校样字体](evidence/run/final/receipt.json)。

按工时安排人工校样可直接运行 `python -B review_demo.py my-queue-session`。[V3 复核流程与误差表](#v3--按容差安排人工校样)

## 快速运行

实测 Linux、Python 3.12.14、FontTools 4.61.1、NumPy 2.3.5、scikit-learn 1.8.0。系统需要含 hb_blob_create_from_file_or_fail 的 HarfBuzz 动态库，Debian 软件包名为 libharfbuzz0b。下列命令在本项目目录执行。具备依赖后，所有步骤离线运行。输出目录取一个新名字。

```sh
python -m pip install -r requirements.txt
python -B v0_probe.py
python -B -m unittest -v test_markseat
python -B demo.py my-session
```

演示从原版 OFL Noto Sans 生成工作副本，移除 q、F、J 的目标锚。训练及建议阶段只收到缺锚的副本。可打开 my-session/review/sheet.svg 比较三个字，读取 my-session/final/accepted.fea 和 my-session/final/receipt.json 核查结果。最终 proof.ttf 是仅含校样所需字形的独立字体。人工核准后，将 FEA 的规则按已有字库的类名和脚本配置合并到设计源。导出包含统一命名的 ACUTE 类，合并时须检查与已有类和规则的冲突。

## 用自己的字体

准备含有 U+0301 及若干已有同类附标锚的静态 TrueType 字体。每个待评字形需要拉丁 Unicode 映射、非空简单轮廓，且在这个 mark-to-base 子表缺少目标类的锚。字形名从源字体的 glyph order 查得。以下完整示例可直接使用随附的缺锚工作字体。

```sh
python -B markseat.py train evidence/run/workfont.ttf my-model
python -B markseat.py suggest evidence/run/workfont.ttf my-model/model.json.gz my-review q F J
```

打开 my-review/sheet.svg。绿色点是所示基字锚，棕色轮廓是移动后的组合急音符。参考字由标准化的 17 维形状特征欧氏距离选择。proposal.json 保留字体、模型指纹、坐标和复核提示。复制 my-review/decisions.json，保留 proposal_sha256，将 decisions 数组逐行写入选择。默认每行跳过，需要至少一行采纳或修正才能生成字体。action 可用 accept、geometry、correct、skip；只有 correct 需要两个整数字体单位坐标 xy。下面这份已填好的决定对应随附的原始建议，可直接重放。

```sh
python -B markseat.py publish evidence/run/workfont.ttf evidence/run/review/proposal.json evidence/run/decisions.json my-proof
```

自行编辑后，将后两个输入换成 my-review/proposal.json 和自己的决定文件即可。工作字体、建议或模型指纹不匹配时重新训练或载入配套文件。程序使用临时目录完成导出、重新打开 GPOS 并以 HarfBuzz 排字，成功后才发布整份输出。没有已确认的决定时不会生成成品。

## 数据、机制和可复现比较

根据 latn 或 DFLT 的默认语言系统找到 mark 特性，逐个子表定位 U+0301 对应的 mark class，再将同一子表的 BaseRecord 坐标作为真值。支持常规 lookup 4 以及 lookup 9 包裹的 lookup 4。示例包含 lookup 3、class 1 的 Noto Sans 和适用扩展子表的 Noto Serif。输入必须有唯一适用子表，GPOS 锚采用静态 format 1。方法聚焦水平排印，不支持可变字体、附标叠加、复合轮廓和多脚本语言规则的自动调和。

模型学习基字锚相对轮廓外框上中点的二维残差。17 项输入来自坐标极值、advance，以及四个高度带以上控制点的横向最小值、均值和最大值。训练使用 64 棵 Extra Trees，每叶至少三个样本，固定种子 11。字符身份及作者锚不进入特征。相同几何和 advance 的训练示例按坐标中位数合并。部署模型以无可执行对象的压缩 JSON 保存树结构、特征定义、来源与版本，可重新加载推理。该模型包含训练字名和坐标，应按对应字库的授权分发。开发和使用过程没有云端推理、字体上传或按次调用费用。

评估先将大小写折叠、NFD 分解后的首字符形成的家族归组，再将共享相同轮廓指纹的家族联结为同一划分单元。使用组名 SHA-256 模 5 划出测试集，训练和测试共享的轮廓指纹数为 0。399 个训练字来自 235 组，133 个测试字来自 64 组。测试完成后才使用全部 532 个已标字形拟合部署模型。误差以二维欧氏距离计，示例字体均为 1,000 units/em。相同输入同时评估几何上中点。第二个条件将 Sans 部署模型直接用于 Serif，共享字符身份，测量字族迁移。

| 条件 | 方法 | 平均误差 | 中位误差 | P90 | 最大误差 |
| --- | --- | ---: | ---: | ---: | ---: |
| Sans 留出 133 字 | 几何 | 35.71 | 18.00 | 95.60 | 299.69 |
| Sans 留出 133 字 | 学习 | 35.77 | 21.88 | 75.36 | 301.78 |
| Serif 528 字 | 几何 | 21.50 | 10.01 | 56.76 | 296.81 |
| Serif 528 字 | 学习 | 25.00 | 14.72 | 56.17 | 254.01 |

同字体留出时，第 90 百分位下降约 20 字体单位，中位数和最坏误差均上升。字族迁移后，模型的平均误差也高于几何法。s_t 合字是两组模型的最坏样本，单个落点难以代表多个视觉重心。程序对字形名含下划线、Unicode 合字及任一特征越过训练范围给出提示。参考字与警告用于选择人工复核顺序，不提供校准概率。准确复现现有作者的坐标只能衡量一致性；演示中的 +37 是已知扰动，其视觉质量没有经过设计师盲评。[逐字留出结果](evidence/run/training/heldout.json) · [跨字族逐字结果](evidence/run/training/style-rows.json)

## 版本证据

- V0 检查了负附标锚、行进宽度及双局部坐标系。原版 q 的作者锚 (308,536)，acutecomb 自身锚 (-272,536)，q 的 advance 为 615。单元测试调用系统 HarfBuzz 得到附标 offset (-35,0)，两坐标闭合。此次探查确认了从 GPOS 取训练标签和独立重新排字的可行性。[V0 原始记录](evidence/v0.json)
- V1 增加分组留出、部署模型、逐字建议、三栏 SVG、决定录入、FEA 编译和重开校验。模拟设计师将 q 从 (286,537) 改为 (323,537)，采纳 F，跳过 J。两次导出重新排字，q 的附标水平移动 37 个单位，F 的记录相同，J 未进入 FEA。输入指纹核对一致。一次越界坐标被拒绝，修正后同一建议成功导出。[对照报告](evidence/run/demo.json) · [修正前的收据](evidence/run/before/receipt.json) · [修正后的校样字体](evidence/run/final/proof.ttf)
- 另一名评审可用上述命令客观复跑，并检查合字反例、源文件不变和授权条件。独立审查与后续阶段由批次协调记录。负责人为本批 P15 项目作者，源码位于本目录。

## 参照、适用差距与授权

- Glyphs 支持设计师设置和重置锚、处理多个母版。Markseat 专注用一个静态字体学习同族落点和导出复核证据，无法替代手动构建字体族的光学校订环境。[Glyphs Handbook · Anchors](https://handbook.glyphsapp.com/anchors/)
- OpenType 规范给出 class、base anchor 与 mark anchor 的局部对应关系。实现覆盖单一急音符、简单基字和唯一适用子表。多语言复杂字体需要执行更全面的子表及脚本条件分析。[OpenType GPOS](https://learn.microsoft.com/en-us/typography/opentype/spec/gpos#lookup-type-4-subtable-mark-to-base-attachment-positioning)
- Adobe 的特性文件规范规定 markClass 和基字定位的语法。校样使用 FontTools 编译并独立回读，FEA 源工程的现有结构和其他定位须在真实字体工程中整合。[AFDKO OpenType Feature File Specification](https://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html)
- 代码和文档使用 MIT。随附两份 Noto Regular 原字体、改名的 Markseat Workshop 工作字和 Markseat Proof 校样字体遵循 SIL OFL 1.1，完整声明在 examples/NOTO-LICENSE.txt。训练材料取自随附字体的轮廓和 GPOS 标签。完整字库 SHA-256 见实际输出。实现使用 FontTools、scikit-learn、NumPy 和系统 HarfBuzz，开发过程采用测试驱动与实际导出回读核查。[字体授权](examples/NOTO-LICENSE.txt) · [上游 Noto](https://github.com/notofonts/noto-fonts/blob/main/LICENSE) · [代码授权](LICENSE)

### V2 · 一字多个 Unicode 码点

独立审查在保留 U+0071 的同时给 q 添加 U+E123，发现旧版倒置 cmap 时覆盖拉丁码点，导致一个合法字形从训练与建议中消失。回归先在旧版重现，带别名 q 的训练行数为 0。修正后，训练、建议及重新排字均在有效 Unicode cmap 内先筛选拉丁码点，同一字形选数值最小者。导出仍保留两个映射。复跑 `python -B alias_check.py`，q 在训练表出现一次，建议与实际排字使用 U+0071，修正坐标 (323,537) 在生成字体中回读与排字均一致。[V2 原始回归结果](evidence/v2-alias.json)

### V3 · 按容差安排人工校样

字体设计师可按一次校样能够容忍的误差选择复核顺序。在 Noto Sans 的 1,000 UPM 设计空间中，0.05 em 等于 50 个字体单位。使用校准模式时，建议器为校准和最终测试分别保留整组字形，并在训练后冻结模型。命令行仍按输入次序输出字样，另生成按风险排序的 review-queue.json。每项记录几何与模型建议的距离、档内实测误差、校准家族数、选用方法及进入人工队列的理由。[预定方法](V3-method.md) · [真实样例队列](evidence/v3/review/review-queue.json)

```sh
python -B review_demo.py my-queue-session
# 或对自己的字体执行下列训练模式，再使用上文的 suggest、publish
python -B markseat.py train evidence/run/workfont.ttf my-calibrated --review-tolerance-em 0.05 --stress-font examples/NotoSerif-Regular.ttf
```

325 个训练字、74 个校准字和 133 个测试字分别来自 179、56、64 个互斥组。先将两种整数落点间距离按 0.015 和 0.050 em 分档。每档以家族等权的平均误差选择模型或几何法，再测量各家族最大误差的第 80 百分位。若此数超过用户容差、支持样本少于八组、轮廓特征越界或为合字，建议先人工检查。近距离档在 40 组上偏好几何法，经验尾值为 0.0469 em；中距离档在 24 组上偏好模型，尾值为 0.1020 em；远距离档只有 3 组。一个家族的不同字可以进入多个档。该尾值描述校准字族的观测，不是每个新字误差的概率保证。[校准参数](evidence/v3/training/policy.json) · [逐字校准记录](evidence/v3/training/calibration.json)

| 0.05 em 容差 | 字形总数 | 建议先查 | 先查队列捕获的超差字 | 较低优先级中仍超差 | 全部采用分档推荐的平均误差 | 全部采用几何的平均误差 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sans 留出 | 133 | 73 | 24 / 33 | 9 / 60 | 0.0384 em | 0.0357 em |
| Serif 跨字族 | 528 | 198 | 52 / 77 | 25 / 330 | 0.0257 em | 0.0215 em |

留出样本中，优先队列覆盖 72.7% 的超差字，检查工作量为全部字形的 54.9%。到 Serif 后，对应比例为 67.5% 和 37.5%。两种条件下几何法的整体平均误差仍更低；排队帮助集中校样注意力，低优先级仍会漏掉超差字。放宽至 0.08 em 后，本批样本的队列相同，Sans 和 Serif 的低优先级样本分别仍有 5、9 字超差。切换真实任务的字族或容差，应阅读新的留出结果。[留出审计](evidence/v3/training/priority-heldout-summary.json) · [跨字族审计](evidence/v3/training/priority-style-summary.json)

样例队列依次为 J、q、F。决定文件支持 recommended 表示使用校准建议的方法，仅对低优先级字形生效。J 若直接使用该选项，导出会返回需明确选点的错误。示例从原字体单独读取其作者坐标 (137,714)，用 correct 录入；q 和 F 确认采用几何法。导出的裁剪字体中，三者均经重新开档和 HarfBuzz 排字复核。指纹绑定、人工修改或跳过的方式与 V1 一致。[实际工作流及重新排字结果](evidence/v3/workflow.json) · [校样字体](evidence/v3/final/proof.ttf)

[独立验收与修正复验](reviews/acceptance.md)
