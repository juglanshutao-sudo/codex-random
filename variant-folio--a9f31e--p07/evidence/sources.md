# 依据与对照

2026-12-01 查阅。三项参照均阅读了具体片段；对第三方工具的比较限于文档和论文，未启动其服务。

| 参照与阅读位置 | 对校勘工作的实际启示 | 本项目的验证与差距 |
|---|---|---|
| [TEI Consortium，P5 4.12.0 第 13 章](https://tei-c.org/release/doc/tei-p5-doc/en/html/TC.html)，§13.1.2–5、§13.2.3；修订 113e933e2 | 第 13.2.3 节给出共享文本、嵌套分支及无首选读法的 Chaucer 例。第 13.1.4 节给出对嵌套 listWit 的组合引用。编辑需要从同一位置还原不同稿本。 | 测四见证，回查原位置，区分无读法和空读法。V1 对残卷区段标记明确报告限制，原规范还涵盖更多校勘法。 |
| [Versioning Machine 5 文档，Recording a List of Witnesses、Using Parallel-Segmentation](https://cattafidigitale.unipa.it/v-machine/documentation.html)，§226–296 对应的网页段落 | 编者可按全句或单词记录异文。读者可看带说明的见证并并列重建。文档的两种示例都需要保留共同文本。 | 核对共享前后缀与局部候选，输出见证清单、TSV 矩阵。该软件还提供图像、音频和浏览器同步阅读。 |
| [Marjorie Burghart，The TEI Critical Apparatus Toolbox，Journal of the TEI](https://journals.openedition.org/jtei/pdf/1520)，§1.1、1.3、2.2.3 | 作者描述准备中世纪版次时，漏录一处见证、输错缩写、尚未选定底本的真实问题。读本需要处理积极和消极校勘表。作者在消极表中用 lemma 填充没有明载读法的见证。 | 严格模式检测漏记与未声明缩写，用显式策略开启消极回退，保留推定标记。该参照另提供传统排版与交互展示。 |

需求证据为规范中的编辑用例和作者的一手工作记录。没有进行用户访谈或外部试用。

## Chaucer 样本来源

数据摘自公版诗作《巴斯妇人序》首行在 TEI P5 §13.2.3 嵌套示例中的三个词组，按该示例逐项保留四份真实稿本的拼法。尤其注意 Hg 的 “thogh”、La 的 “thouh” 和 Ra2 的 “none auctorite”。该章其他示例也使用首行，但可能演示不同转录和分段；预期结果专据此例。去掉了规范为了演示而假定的 Chi3 抄本与外层分支，添加了文件头、描述、局部 ID 和首词 lemma 标记。此材料是教学用摘录，未直接核对手稿图像。[TEI P5 §13.2.3](https://tei-c.org/release/doc/tei-p5-doc/en/html/TC.html#TCAPPS)

examples/work-in-progress.xml 是自行构造的冲突样本，A/B 共享组、B 带两项候选、C 明载省文，用以重现编辑期的漏记与歧义。该材料没有历史来源。

四份见证的三个异文单元改编自 TEI Consortium 编《TEI P5 Guidelines》4.12.0（修订 113e933e2）第 13.2.3 节。现代编码示例在此按 CC BY 3.0 Unported 使用。上文列出了对原例的更改。[固定版原例](https://tei-c.org/Vault/P5/4.12.0/doc/tei-p5-doc/en/html/TC.html#TCAPPS) · [TEI 许可说明](https://www.tei-c.org/guidelines/licensing-and-citation/) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)
