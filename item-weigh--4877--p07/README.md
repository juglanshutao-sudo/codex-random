# 试题计分镜

测评编辑可以在交付前打开一份 QTI 2.1 选择题，查看每一种合法作答能得几分。示例里，仅选“更换桌面壁纸”也能拿 0.5 分，选择两项正确答案后再勾这一项仍拿满分。清单把两种现象分别追溯到默认映射和分数上限。

在本目录使用 Python 3.10 或更高版本，离线运行，无第三方依赖。

```bash
python3 -B weigh.py examples/press-check.xml --all
```

[示例题](examples/press-check.xml) · [实际输出](evidence/press-check.txt) · [真实输入运行记录](evidence/official.jsonl) · [研发实录](DEVELOPMENT.md)

## 读一份自己的题

将命令的 XML 路径换为单题文件。默认先看 20 行，`--show 0` 只显示摘要，`--all` 列全。加 `--json` 可重定向到审校档案。每个分数都有组合数和一个可复现的作答，映射题逐行给出限分前的原始分。展示行数只影响清单长度，分布与复核提示始终使用全部合法组合。退出码 0 表示完成计算，2 表示未能评分。提示是编辑裁决的线索，即使发现同分作答也返回 0。

| 输入条件 | 计算与边界 |
| --- | --- |
| 静态 QTI 2.1 单选或多选 | 一个 choiceInteraction，标准模板绑定 RESPONSE、SCORE。按选项 ID 比较，打乱呈现顺序不改变得分。 |
| match_correct | 标准答案精确匹配为 1，其他为 0。标准答案被数量约束排除时特别标明。 |
| map_response | 选中项逐项查映射，缺项采用 defaultValue，求和后应用上下限。若没有标准答案，仍可列出分布。 |
| 未作答、数量约束 | minChoices 默认为 0，未答只在下限为 0 时列入，并依模板得 0。maxChoices=0 或省略代表无选择数量上限，必须是 multiple。 |
| 文件、数值、规模 | UTF-8，512 KiB 以内，1–80 个 ASCII 选项标识（每个最多 128 字符），最多 65,536 个合法组合。数量先算，越限报出总数。有限十进制分值至多 24 个有效数位、内部指数绝对值至多 24，求和保留十进制精度。 |
| 范围外 | ZIP 包、其他 QTI 版本、多交互、外部模板、自定义处理、自适应题、条件显示、默认作答值不在支持范围。输出只描述此 XML 的模板行为。工具不执行完整 XML Schema 校验，也不预测特定 LMS 导入后的成绩。 |

## 需求与参照

2026-11-26，Learning Equality Studio 的问题报告记录了编辑后多选题可选项数改变、映射的 0.5 分丢失。这是作者报告的 QTI 3 工作流。此项目针对同样的评分检查需求，在 2.1 明确界定的模板子集中逐组合复核。实际试用者反馈、LMS 导入比对和节省的人工时间均未采集。[原始问题 #6476](https://github.com/learningequality/studio/issues/6476)

| 阅读的公开参照（2026-12-02） | 可核实做法 | 本项目的选择与差距 |
| --- | --- | --- |
| [Citolab QTI Scoring Engine](https://github.com/Citolab/qti-scoring-engine) | 从 assessment results 的 candidateResponse 运行响应和试卷结果处理，可输出日志 | 本项目主动构造全部合法响应。当前仅能解释两种标准模板，不能接收作答结果包或给整张试卷结分。 |
| [Learnosity QTI](https://github.com/Learnosity/learnosity-qti#scoring) | 文档用 match_correct 和含 mapping 的 map_response 在 QTI 2.1 与 Learnosity 之间转题 | 本项目保留 XML 输入、输出分数证据；未实现格式转换与平台评分等价性验证。 |
| [OAT QTI SDK](https://github.com/oat-sa/qti-sdk#qti-item-session-management) | PHP SDK 提供试题会话、规则引擎、模板和呈现，并用水的组成示例说明会话 | 本项目用相同公开例题对照全量分布。会话、重试、反馈和呈现超出范围。 |

事实依据为 1EdTech 正式信息模型，及两份模板明确的 RESPONSE/SCORE 标识和空答分支。工具把未知题型或不受支持的计分方式报错。编辑判断“哪一种得分符合教学意图”属于人工决策。[信息模型](https://www.imsglobal.org/question/qtiv2p1/imsqti_infov2p1.html) · [match_correct 模板](https://www.imsglobal.org/sites/default/files/question/qti_v2p1/rptemplates/match_correct) · [map_response 模板](https://www.imsglobal.org/sites/default/files/question/qti_v2p1/rptemplates/map_response)

## 复验与来源

```bash
python3 -B -m unittest discover -s checks -v
python3 -B checks/v0.py
python3 -B checks/official.py
```

前两条离线运行。第一条以独立位向量和有理数运算复核五项题的选择边界、完整组合与精确得分，另检验 65,536 种上限、缺失答案、非法 XML 及命令行。第三条联网读取三份 1EdTech 示例，先校验文件 SHA-256，再复算两份题及一份不支持的自定义规则。官方单选题有 4 种作答，多选题有 64 种。原文件在来源站点，仓库内保留计算数据与散列。[官方示例索引](https://www.imsglobal.org/question/qtiv2p1/imsqti_implv2p1.html)

原创程序、印前题、测试与文档适用 [MIT 许可证](LICENSE)。1EdTech 与原作者保有其官方资料与示例的权利；本项目未重新发布第三方题文或图片。

## 修订前后有哪些作答改变了得分

运行 `python3 -B weigh.py examples/press-revised.xml --compare examples/press-check.xml --all`。示例把默认选项分值从 0.5 改为 0，并将可选项数限制为 2。按相同题号和同一组选项标识符逐组合对照，分别列出分数变化、失去或新增提交资格的作答。即使两份 XML 里的选项顺序发生变化，仍可对照同一组答案。图片选项采用替代文字，没有可读标签时会给出提示。[全部修订见证](evidence/revision-diff.json)

[独立初审、终审及受审提交](reviews/README.md)
