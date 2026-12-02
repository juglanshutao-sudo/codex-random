# 批次交付文档独立核查

2026-12-02 UTC，批次 20261201-68f0cdf3，核查人 /root/audit_sources。范围为 16 项交付工作树中全部项目 README、主协议或设计说明、补充设计及研发记录。共读取 42 份 Markdown，不含被撤回的旧选题和独立评审页。用 Pandoc 的 GFM 解析器提取相对链接与图片，并从每份文档所在目录逐个查验目标。375 次相对引用的文件或目录均存在。此检查覆盖引用路径及来源与陈述的对应关系，不代替功能验收或逐件第三方版权审查。

16 项各有至少三组具名参照，均记录了具体借鉴的能力和本项目的取舍。下表的数量是实际逐项核对的下限；同一产品或同一规范的若干章节合算一组。9 个标为需求依据的项目均有可追溯出处，涵盖四个实用软件项目 P05、P07、P08、P09。公开工作流程和问题记录支持这些需求的存在，文档中没有用户人数、采用率或可推广的节时测量。

| 项目与记录 | 独立参照组 | 核过的内容与适用范围 | 需求依据或立项类型 |
| --- | ---: | --- | --- |
| [P01 旋树迁徙](../../../splay-migration--68f0cdf3--p01/PROTOCOL.md) | 3 | Sleator–Tarjan 的伸展步骤、Tarjan 的顺序访问界、Lee–Martel 的机时试验。只给固定初态和人工计价的有限轨迹结论。 | 探索 |
| [P02 分层果园](../../../strata-orchard--68f0cdf3--p02/docs/protocol.md) | 4 | McKay、Stein、SciPy、Owen。区分逐轴单调条件、可加分解的大样本结果、强度一 LHS 和有限样本上界。 | 探索 |
| [P03 消去秩册](../../../rank-cancellation--68f0cdf3--p03/docs/protocol.md) | 3 | SciPy 最大横截、NetworkX 最小覆盖、FLINT 素数域秩。固定域中的结构上界与实际可达秩分开。 | 探索 |
| [P04 时距带](../../../tempo-ribbon--68f0cdf3--p04/PROTOCOL.md) | 3 | tslearn 递推、Müller 的斜率与全局带约束、DTAIDistance 的剪枝与回溯。只量访问数和模拟时钟误差。 | 探索 |
| [P05 字体点名册](../../../font-rollcall--68f0cdf3--p05/README.md) | 3 | Microsoft OpenType 的 name/OS/2/head 合算一组，另有 Apple 字体命名和 Fontconfig 实跑。区分文件冲突定位与真实客户端安装。 | Adobe 排障、Apple 字体名表记录内部名相同导致字体添加或激活冲突。 |
| [P06 Helium Cup](../../../helium-cup--68f0cdf3--p06/docs/design.md) | 3 | EduPyc 双向平衡方程、AccuPyc 重复统计、Ultrapyc 双向气流。使用公开实验压力数值复算，未联调实物。 | IODP 第 330 航次记录标样、检查球和样品复核，EduPyc 工作表说明原有手算步骤。 |
| [P07 感光楔账本](../../../wedge-ledger--68f0cdf3--p07/README.md) | 3 | film_tests 的实测 CSV、BTZS 的梯度端点、Dan Mc 的 H–D 规程。试片与校准楔可复核，未重新测量胶片。 | Dan Mc 实际分开测定和移交多个密度读数。档案减少手工拼接属于设计推断。 |
| [P08 重试采石场](../../../retry-quarry--68f0cdf3--p08/README.md) | 3 | Surefire 的重试 XML、GitLab 同名结果处理与作业状态、Node 内置报告器的实际输出。工具读取历史记录，运行测试仍由外层执行。 | pytest 记录间歇失败的调查成本，GitLab 手册记录重名与作业状态的限制。 |
| [P09 网格折边](../../../mesh-hem--68f0cdf3--p09/README.md) | 3 | Blender 的 OBJ 导出和检查流程、Trimesh 两种边属性、CGAL 曲面拓扑。范围是回定位文件与拓扑检查。 | Blender 公开的 3D Print Toolbox 含非流形与邻接方向检查。源文档及源代码皆可追溯。 |
| [P10 双机幻灯谱](../../../lantern-dissolve--68f0cdf3--p10/docs/design.md) | 3 | Kodak 托盘/规格手册合算一组，另有 O’Connor 的设备对照和巴尔的摩艺术博物馆策展记录。光强谱和机械预算仅作离线预演。 | 《Slow Dissolve》实录同 cue track 在不同设备的淡变差异，博物馆材料记录双机作品。 |
| [P11 盐场值班](../../../salt-cairn--68f0cdf3--p11/README.md) | 3 | Sagrada 的骰面约束、Railroad Ink Challenge 的共享目标与逐轮骰面、Into the Breach 的威胁预告。对照机制和信息呈现。 | 游戏体验 |
| [P12 楼影手册](../../../skyline-folio--68f0cdf3--p12/docs/design.md) | 3 | Simon Tatham Towers、Grandmaster Puzzles、Puzzle Skyscrapers。分别对应视向、题解分离和打印重玩；未测玩家难度。 | 游戏体验 |
| [P13 句法层台](../../../parse-terrace--68f0cdf3--p13/README.md) | 3 | NLTK 的跨度歧义、Lark 的共享打包森林、nearley 的多结果。对照文档与示例，工具只处理有限二叉文法和完整 token 数组。 | 基础系统，未计需求配额 |
| [P14 圆镜摹印](../../../mirror-annulus--68f0cdf3--p14/docs/design.md) | 4 | Science in School 教案、Hunt–MacKay 摘要、De Comité 作者构造、Jacek 工具。归档限光路与数字纸样，未做实体成像。 | Science in School 的课堂活动记录 A4 印样、镜筒尺寸和学生换图；另有作者公开的工具交付形式。 |
| [P15 字节译判台](../../../codec-verdict--68f0cdf3--p15/README.md) | 3 | chardet、charset-normalizer、file 均注明版本与本机样本输出。真实翻译语料被合成编码，未知档案分布未验证。 | Python codecs 与 WHATWG 文档给出编码不可唯一识别和遗留标签约束。为技术需求出处，未验证采用率。 |
| [P16 正弦规量块组](../../../sine-stack--68f0cdf3--p16/docs/design.md) | 4 | Suburban Tool 正弦规、Mitutoyo 量块目录、NIST Gage Block Handbook、NIST TN 1297。报告输入界值传播，未做校准认证。 | 正弦规使用指南与厂家库存规格记录角度转堆高及配组流程。公差设定为演示假定。 |

## 发现和处置

1. **P10 的两条 Kodak 原站链接均曾返回 404。** 已在交付工作树里核见替换为厂家原手册的可读存档。操作手册 PDF 第 9–11 页（印刷页 5–7）给出托盘零位对准、装片与锁环。维修手册 PDF 第 40 页的规格表给出 1 秒换片，仅支持该手册所列机型。离线预演使用的可调换片预算与这条规格的适用范围分别列明。[操作手册 PDF 第 9 页](https://cfargo.com/pdf/kodak/user/5B4904.pdf#page=9) · [维修手册 PDF 第 40 页](https://cfargo.com/pdf/kodak/5440/NonBooks/sm5440_1.pdf#page=40) · [专业保护案例](https://resources.culturalheritage.org/emg-review/volume-4-2015-2016/oconnor/)
2. **P15 原文错引 Python Unicode HOWTO 的读写小节。** 关于缺乏外部信息时无法可靠确定编码的依据，位于标准库 codecs 的 *Encodings and Unicode*。已复读交付 README，引用与小节均已更正。WHATWG 标准支持遗留标签规则；本机三个检测器的比较提供另一条独立依据。[Python codecs](https://docs.python.org/3/library/codecs.html#encodings-and-unicode) · [WHATWG Encoding](https://encoding.spec.whatwg.org/)
3. **部分站点限制直接抓取。** P09 Blender 3.3 英文手册本次抓取返回 402，官方检索摘要及 Blender 插件代码均列有非流形与相邻方向检查。P11 Subset Games 页面返回 403，作者发布的商店说明可核“敌方攻击预告”。P14 Hunt–MacKay 可从发布者检索到论文与摘要，项目已声明只采用摘要背景。P15 的 file 首页曾返回 502，同一工具另有上游代码镜像。这些响应不能单独证明页面对所有读者永久失效。[Blender 实现](https://github.com/blender/blender-addons/blob/main/object_print3d_utils/operators.py) · [Into the Breach 作者商店页](https://store.steampowered.com/app/590380/Into_The_Breach/) · [Hunt 与 MacKay 摘要](https://www.tandfonline.com/doi/abs/10.1080/17513472.2010.501422) · [file 项目镜像](https://github.com/file/file)
4. **需求证据日期。** P15、P16 的需求段给出来源和版本或研究对象，审查时未见作者分别记录这些资料的访问日期。本次独立复核日期为 2026-12-02 UTC。作为九项需求出处的额外抽查，P05 的 Adobe 文档确实记录了不同显示名共享内部 PostScript 名，P06 的 IODP 方法记录了校准球和检查球，P14 教案的第三项活动要求学生制作自己的变形画，P16 的美国量块目录 PDF 第 16 页含公制方形 32 件套。[Adobe](https://helpx.adobe.com/fonts/web/getting-and-using-fonts/font-addition-errors.html) · [IODP](https://publications.iodp.org/proceedings/330/102/102_8.htm) · [Science in School](https://scienceinschool.org/article/2024/exploring-anamorphosis/) · [Mitutoyo 目录第 16 页](https://www.mitutoyo.com/webfoo/wp-content/uploads/E_section-1.pdf#page=16)
