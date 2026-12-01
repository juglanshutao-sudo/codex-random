# 蓝晒标本 · Contact Garden

一册虚构的海岸植物接触印相。第一张可以循着镰形小叶找到羽轴，第二张可在两片叶子相压处看到近白的透射差，第三张的细梗分出带肋的种囊。图版适合做小幅版画、卡片和插画构图习作。每株植物从参数和种子生长，纸张、排字和植物路径都能在矢量编辑器中单独编辑。

![三个独立标本的蓝晒接触印相，依次为潮汐蕾蕨、盐帆草和盐沼灯枝。](examples/ebb-tide/contact-sheet.png)

[打开完整矢量联印](examples/ebb-tide/contact-sheet.svg) · [潮汐蕾蕨](examples/ebb-tide/01-lace.svg) · [盐帆草](examples/ebb-tide/02-sail.svg) · [盐沼灯枝](examples/ebb-tide/03-lantern.svg) · [样张参数](examples/ebb-tide/edition.json)

## 印一册

从本项目目录运行。生成 SVG 和清单只需 Python 3.10+ 标准库。附印 PNG 时需要命令行可用的 Inkscape。此处在 Linux 的 Python 3.12、Inkscape 1.4 上验证。

```sh
python3 contact_garden.py --seed ebb-tide --family mixed --count 3 --exposure 0.70 --paper folio --grain 0.75 --pressure 0.66 --png --out my-edition
python3 contact_garden.py --seed 海风 --family lace --count 4 --exposure .35 --paper square --out four-ferns
```

输出选择一个尚不存在的目录。各编号 SVG 都能独立打开，联印 SVG 内嵌全部路径。清单逐张给出参数、标题、图版序号、形态 SHA-256 和英文器官说明。编号是种子的一部分，将同一册由三张增加为六张时前三张的文件保持一致。印张内短码是种子摘要，重印请使用清单里的完整种子。

| 选项 | 含义 |
| --- | --- |
| `--family` | `lace` 羽轴与镰形小叶，`sail` 宽叶与侧脉，`lantern` 分叉果梗与种囊，`mixed` 按这个顺序排印 |
| `--seed`、`--count` | 同一版次的文字种子与 1 至 24 张个体印相 |
| `--paper` | `folio` 600×800，`square` 680×680，`wide` 850×620，单位为 SVG 用户单位 |
| `--exposure` | 0 至 1，控制蓝底显色与标本透射 |
| `--pressure` | 0 至 1，低压的悬空组织投下柔软接触影，高压使轮廓贴紧纸面 |
| `--grain` | 0 至 1，控制纸面纹理强度 |
| `--png` | 另印 720 像素宽的单张和 1080 像素宽的整版校样 |

大幅印刷可用 Inkscape 将矢量单张导出，例如 `inkscape my-edition/01-lace.svg -w 2400 -o large.png`。SVG 的字体栈优先 DejaVu Sans Mono 和 Liberation Serif，换字体会影响字宽。SVG 的几何路径和参数不依赖系统字体。建议编辑路径前另存副本，再在 XML 编辑器内找到编号对应的 `growth` 定义；图版的 `impression` 组同时引用这套轮廓。

## 读校样

左上为短曝光、低压，右上只增加压紧程度；下一排是相同叶片在长曝光下的表现。观察中间交叉处、叶脉和右侧的叶缘，压紧保留更多中间调的细节。每格来自 1200 像素宽原版的同一处。

![同一对宽叶在两档曝光和两档玻璃压力下的局部校样](examples/press-study.png)

同属的三株潮汐蕾蕨只更换种子，方纸、曝光和压力相同。右侧种子为“漂沙”。

![三枚种子生成的同属羽叶，在相同纸面上的左倾、右倾、枝距与小叶密度](examples/family-study.png)

## 生成依据

侧枝从各自的母轴节点长出，以弯曲中线和局部切向确定叶片角度。越近枝尖，支轴逐步变细。羽状枝形成两级互生小叶，卷曲的幼叶从近根处分出；宽叶在中脉两侧发出弧脉，种囊顺重力方向垂于分叉果梗。种子、编号、族别、轴号、节点号派生独立伪随机流。曝光、玻璃压力和纸纹只在印相阶段使用。茎、平展叶片和鼓起的组织分成三个离纸高度；压力影响投影距离、影缘宽度与直印强度。重叠处累计遮光，在 SVG 中用淡纸色的透明叠绘表达，纸纹叠在印层上。

## 验证与边界

```sh
python3 -B test_prints.py
python3 -B review/check_contact.py
python3 -B review/proof.py --out my-proofs
```

第一条只需标准库，核对重印、扩册、编码、拒绝输入和 SVG 引用。后两条需 Inkscape 与 Pillow；此处使用 Pillow 13.0.0。九个 240 像素宽的独立器官蒙版覆盖纸面 2.03% 至 5.57%，全部留在版框内。1200 像素宽宽叶校样中，单改压力和单改曝光的局部平均 RGB 绝对差分别为 2.125 和 35.680。实物纸张、打印机与工作室压玻璃条件尚无对照；上述像素量以本版渲染器为准。

[阶段试验与审查记录](review/ITERATIONS.md) · [原始蒙版与曝光结果](review/v3-proof.json)

## 参照与许可

- Anna Atkins 的《Photographs of British Algae: Cyanotype Impressions》以蓝底浅色真实轮廓组成图册。这里借鉴一张一标本的编辑尺度，用原创枝序和数值种子制作可重印的虚构馆藏。该馆藏标为公有领域。[大都会艺术博物馆藏品 2005.100.557 (1)](https://www.metmuseum.org/art/collection/search/291498)
- Talbot 的《Buckler Fern》把蕨叶贴在感光纸上，留下真实小叶间隙。潮汐蕾蕨使用带方向的二级羽轴，生长时产生窄缝和重叠，纸面记录同一原点伸出的几支叶。馆图与原作均未复制。[V&A 无相机摄影专题](https://www.vam.ac.uk/articles/cameraless-photography)
- Prusinkiewicz 与 Lindenmayer 的《The Algorithmic Beauty of Plants》以形式化规则描述植物结构。这里采用三个有界的器官产生式，分开局部随机流和感光层，输出带版次的可编辑二维印相。书中的公式图、示例程序及素材均未纳入本项目。[作者所在研究组的书籍入口](https://algorithmicbotany.org/papers/#abop)

生成器及说明采用 [MIT 许可证](LICENSE)。本仓库原创范例 SVG、PNG 以及程序生成的原创印相按 [CC0 1.0](ART-LICENSE) 释出。图库、字体和第三方作品未打包。此项目表现虚构植物和数字曝光关系，实物蓝晒的化学反应、光源与冲洗不在模型中。
