# 来源、实际需求和参照

**档案需求。** Stanford Libraries 记载了为了保存、开放纸卷馆藏而开展的光学扫描项目。SUPRA 的研究说明从实物到影像、孔洞 MIDI 和带表现力 MIDI 的各阶段。Craig Sapp 的分辨率实验额外邀请其他纸卷识别方案用其已测坐标进行比较。由此推断档案人员需要从音符回查原图，尤其是在拼接和异常片段上。测试覆盖一个公开历史片段与可控扰动。没有估算使用人数或节约工时。[Stanford Digitization Services](https://digitization.library.stanford.edu/special-projects) · [SUPRA 研究](https://zenodo.org/records/3527858) · [分辨率实验](https://pianoroll.sapp.org/resolution/)

| 查阅的三个项目 | 实际参考的能力 | 本项目的实现、验证与差距 |
| --- | --- | --- |
| roll-image-parser。核读工具列表、孔位表、纸带漂移表与 MIDI 章节。 | 单孔对应边界、图像质量检查、纸桥前后两层解释以及沿程横漂。 | 本工具保留每个片段的原始证据，接受分段线性偏移，用漂移夹具复验位置。完整卷面的自动漂移、撕裂识别和版式校准仍是参照工具的优势。[工具文档](https://github.com/pianoroll/roll-image-parser) |
| roll-wrangler。核读按 DRUID 下载并生成原始、组合音符及表现 MIDI 的流程。 | 单个孔与多个孔合成的音符应可分别追溯。 | V3 增加可选的纸桥宽度和 bridges.csv。9 个测试之一用三个孔检验续音与重奏。这里关注可审查的图块，没有集成 SDR 批量抓取、踏板或表现解码。[派生文件说明](https://github.com/pianoroll/roll-wrangler) |
| PlaySK Piano Roll Reader。核读虚拟 tracker bar、图像格式、气动表现模拟和 MIDI 输出的操作说明。 | 数据解释依赖轨道配置，用户需要知道何种滚筒配置与像素对应。 | 校准文件显式列出音孔中心与音高，输出可在 MIDI 播放器复查。参照具备实时表情和虚拟键盘设备；本项目提供静态、可哈希复现的档案表。[软件说明](https://github.com/nai-kon/PlaySK-Piano-Roll-Reader) |

上述比对依据在 2026-12-01 查阅的文档。没有运行三个外部系统或移用其实现。

## 实物样本与材料归属

原纸卷为 1915 年 11 月 Duo-Art 5696，Saint-Saëns 弹奏自己的《Samson and Delilah Improvisation》。Craig Sapp 的分辨率研究在距首音约 71 英寸处取样，提供 600 dpi 扫描及下采样版本。我们实际取得 571 × 558 的 300 dpi 灰度图，文件 SHA-256 为 `23dfbdda848b86dad35cc4b6f79db89cc5d000142eb4f379fa977cb973523412`。其中每英寸 9 轨、孔径 1.692 mm 及人工圆心坐标均取自研究者的实测说明。为验证边界，只摘录每组最前与最后圆心的水平测量值于 samples/measured.csv。演示赋予的音高、方向和速度见首页。[研究页面与原始测量](https://pianoroll.sapp.org/resolution/) · [灰度原图](https://pianoroll.sapp.org/images/resolution/300dpi-8bit.png)

离线样本是从纸卷中提取的孔洞几何，去除纸张纹理后按 [0,330)、[260,571) 裁成两片，后片反向反相以验证归一化。西片和东片的反转不代表档案的不同扫描批次。上游扫描页未标注图像的单独再分发许可；仓库仅随附测量几何和派生数据，原灰度图由复现实验向原站获取。原创实现、图表、测试和脚本由本项目编写，未复制第三方程序。Pillow 使用开源 HPND 许可。[Pillow 许可证](https://github.com/python-pillow/Pillow/blob/main/LICENSE)
