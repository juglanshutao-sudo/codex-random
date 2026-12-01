# 馆藏需要、对标与来源

资料于 2026-12-01 查阅。以下是实际读到的结构和本项目的取舍。

| 直接资料 | 如何进入实现 | 仍有的差距 |
|---|---|---|
| VisColl 的 Collation 页解释折帖、单叶、公式风格及数字化图像缺乏的实物线索，并描述其与 Bibliotheca Philadelphiensis 的馆藏编目整合。 | 保留逐帖来源图，同一组材料同时导出展纸表和纸上结构图。 | VisColl 的 XML 模型可描述较复杂的附着和书页图像；此工具面向小型离线复核，不转换 VisColl XML。 [VisColl](https://viscoll.org/collation/) |
| TEI P5 2.7.0 手稿描述第 10.7.1.3–4 节。范例中第一位经剪裁，残留狭条，其余叶可分别列出对叶。下节另述原编和现代叶码。 | 用不同字段记录位号与现叶码，允许残根作为配对端点。 | 本版本支持同一记录的一套现行叶码，其他编次需记入出处。 [TEI 原文](https://tei-c.org/Vault/P5/2.7.0/doc/tei-p5-doc/en/html/MS.html#msphco) |
| Medieval Manuscripts in Cambridge Libraries，Jesus College MS Q.D.2，Collation。第 11 帖四位，第 2 位缺失，存 ff.71–73。另有第 7 帖贴条不计位的例子。 | examples 的真实摘录仅录第 11 帖；按馆目给出的区段和缺位依次安排 71、72、73。未记录残根，故使用 unrecorded；馆目未列明对叶。 | 本作无馆藏照片或第一手验纸结果，样本没有为馆方新增实物结论。 [馆藏记录](https://medieval.lib.cam.ac.uk/catalogue/Jesus/MS-JESUS-COLLEGE-Q-D-00002) |

直接证据是公开的专业编目实践与馆方实际描述。用独立命令和机器可读旁证改善二次核对是项目设计推断，尚无机构委托、用户访谈或节省时间的实测。

**材料权属。** examples/jesus-qd2.json 仅使用上述馆目公开的事实（架号、位数、缺位和叶码），以原创简述编写；未复制馆藏图像、馆目段落或第三方代码。examples/cabinet.json 为项目作者设计的教学模型，与真实剑桥手稿无关。作者将两份示例中的原创编排与说明以 CC0 1.0 提供。[CC0](https://creativecommons.org/publicdomain/zero/1.0/)


**后续馆藏校验。** Cambridge University Library MS Nn.2.41 的 Foliation 明说 503 与 509 两个号码分配给已失叶。Collation 的第 53 帖共八位，首位和第七位失去。examples/nn241.json 取这两项独立事实结合现存 504–508、510 的顺序，以原创文字记录；不复制馆藏图像。示例新增缺叶专用检索，因此缺叶既能依照馆目查号，又不进入现叶清单。原创编排同上按 CC0 提供。[Cambridge, University Library, MS Nn.2.41](https://medieval.lib.cam.ac.uk/catalogue/University%20Library/MS-NN-00002-00041)
