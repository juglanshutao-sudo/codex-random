> Historical proposal. FITS project registered as batch 20261201-2cf221aeab, slot P08. EPUB was rejected.

# P08 Frame Relay · FITS 检测器坐标裁剪转移

负责人 /root/p08。实用工具，coordination_pending。仪器数据整理者从未压缩二维 FITS 主图或 IMAGE 扩展截取及反向重排像素后，需要保留检测器位置，验算局部坐标到物理坐标，交接可重开的 FITS 子图。HDU 目录仅用于选图。核心是把带端点方向的一基切片仿射组合到完整二维 CD 或 PC/CDELT 矩阵与 CRPIX，切出逐像素对应的图，再逆向核对；输出保留所有像素精度、采样方向和关键标量校准元数据、转移证明。二维线性检测器坐标限定为 LINEAR，无球面投影、畸变或真实天区定位声明。验收包括含剪切和轴反转的非对角矩阵、不同 BITPIX、完整场及单像素、损坏头/缺数据、拒绝含未识别坐标模型的输入。严禁静默遗留会失效的 checksum 或变形参数。主要不确定性是多种坐标编码的适用边界。

实际查证的需求和参照（2026-12-01 UTC）。Astropy Cutout2D 源码文档承诺新数组的 WCS，实有对切图起点的 crpix 平移；ccdproc trim_image 提供 FITS section 表达裁剪，是裁去相机多余区域的工作流程依据；CFITSIO imcompress.c 的矩形区域和镜像索引展示反向切片的像素访问。三者实际查看源码，未运行这些库。这说明裁剪、坐标继承、反向选择各自有真实使用路径；针对检测器坐标出具独立核对报告的便利属于产品推断。对应 blob e1ebd8c4187a96899c40bf388be977ccfb6152ea、16ff9f616749d860e3f887768f9fa6befd30b979、33563af46d260d8d18713dbe25b43ef7e529f12c。[Astropy](https://github.com/astropy/astropy/blob/main/astropy/nddata/utils.py) · [ccdproc](https://github.com/astropy/ccdproc/blob/main/ccdproc/core.py) · [CFITSIO](https://github.com/HEASARC/cfitsio/blob/develop/imcompress.c)

相近登记核对：hduatlas 读取图像窗口与标量物理值，hdu-ledger 清点布局与 checksum，已有拍摄会话和曝光计时工具分别分组和归约数据。本项目写出新的可用 FITS 子图，保持坐标模型并给出两向校准误差。原 EPUB 选题与 spine-walk 撞题，保留其调研作淘汰备选。

---

# P08 Spinewalk · EPUB 3 导航覆盖检查

候选负责人 /root/p08。coordination_pending。价值为实用需求。出版编辑在 EPUB 包发版前核对目录跳转、主阅读顺序、同页多个节和补充内容；人手在阅读器里点检时难以区分漏项与有意省略。目标是产生可以重开的按阅读顺序排列的证据报告，给编辑做判断。

2026-12-01 UTC 实读以下项目。EPUBCheck README 将命令行合规验证列为官方用途，blob 0eb83fa3494e881e77ef1da5ec98d3b24ce12384。DAISY Ace README 明示自动评估只能辅助人工无障碍检查，blob f482f46f2fbf38d68afa0c10ab9ad77a6e88f2f5。这是发布检查流程的直接依据；对逐章定位效率的改善属于待验证的产品推断。[EPUBCheck](https://github.com/w3c/epubcheck) · [Ace](https://github.com/daisy/ace)

第三参照为 Standard Ebooks 《傲慢与偏见》。实际查看 package spine 与目录、landmarks 两个 nav，章链接使用相对路径，两类 nav 的目的不同。OPF blob 912f10dfd640226c04825f96951268e3cace3a16，TOC blob 4186f226b31cc76ee27333be719a82918f807246。另读 Accessible EPUB 3 的 package.opf，含 tableOfContents 可访问性元数据。仅查阅这些文件，未运行第三方工具。[Standard Ebooks](https://github.com/standardebooks/jane-austen_pride-and-prejudice/tree/master/src/epub) · [IDPF 示例](https://github.com/IDPF/epub3-samples/tree/main/30/accessible_epub_3)

操作：输入 EPUB 或解包目录，生成按 spine 排序的覆盖矩阵、TOC 标签到文档及 ID 的诊断，文本或 JSON 导出，并给出问题级别。缺少目标、重复 ID、悬空 idref 为错误；未在 TOC 列出的线性页仅提示编辑复核；非线性、目录自身和 landmarks 分列。主要挑战为包内相对 URI、百分号与 fragment、跨文档顺序和单文件多节；最大不确定性是编辑意图不能从目录机械判定。与通用 EPUBCheck/Ace 的差异为面向阅读顺序和人工检查的逐项证据。需 Python 标准库与合法样本。验收用实际出版样本 + 自制损坏变体，校验覆盖矩阵、重复链接、锚点丢失、非线性条目及无效容器；无版权授权的书稿正文不随产品发布。

独立备选：雨声纸谱，由逐滴事件经带阻尼共振器合成 WAV，导出同种子可复现的节奏谱与音轨。难点为瞬态峰值和谱/音一致；用频谱及打击时刻回读验证，需本地音频渲染与试听。
