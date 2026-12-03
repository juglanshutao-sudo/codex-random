# 参照与迁移依据

2026-12-02 查阅原始资料；2026-12-03 使用锁定的样本和模式复验。直接可观察的需求是题库工具允许用户维护和交换可评分题目。Moodle 的文本输入与 QTI 包的输出各自有正式示例。设计师能通过批量迁移减少重录是由此作出的推断，本次没有测量教师用时或对用户做访谈。

| 实读来源 | 查阅内容与采用的机制 | V1 的范围 |
| --- | --- | --- |
| Moodle 4.5 GIFT 夹具和导入实现 | 查看 Q2 的三项答案和逐项反馈、colours 的两条 +50% 和两条 −100% 以及两个同名判断题。源码先屏蔽转义，再用未转义的等号判断单选，判断题反馈顺序为先错后对 | 提取上述四个上游题实际运行。匹配、简答等其他块返回诊断。保留无标签的指定格式文本；富文本留给人工处理。[夹具](https://raw.githubusercontent.com/moodle/moodle/MOODLE_405_STABLE/question/format/gift/tests/fixtures/questions.gift.txt) · [导入器](https://github.com/moodle/moodle/blob/MOODLE_405_STABLE/question/format/gift/format.php) |
| Moodle multichoice 评分实现 | 分别阅读单选与多选的 grade_response。前者直接返回所选 fraction，后者逐项相加后限制为 0–1 | 用不同映射下界实现两类题，覆盖单选罚分以及选错抵消多选正确项的案例。题库层按一题一分归一化。[评分实现](https://github.com/moodle/moodle/blob/MOODLE_405_STABLE/question/type/multichoice/question.php) |
| 1EdTech QTI 3 Beginner’s Guide 与官方 simple.zip | 解开原包，核对根清单命名空间、资源类型 imsqti_item_xmlv3p0、href 与 file 路径。参照题使用单响应、SCORE 和 match_correct 模板 | 输出使用同类题资源，逐题写清单和相对路径。示范包的技术元数据与嵌入图片超出本工具的纯文本范围。[题库指南](https://www.imsglobal.org/spec/qti/v3p0/guide) · [官方包](https://github.com/IMSGlobal/qti-examples/tree/master/qtiv3-examples/packaging/simple) |
| QTI v3 Implementation Guide 与 3.0.1 item XSD | 查阅 map_response、qti-map-response、自定义 response-condition、反馈与 qti-content-body 的结构；实际递归编译 10 个模式文件，并验证官方样题与四个输出 XML | 明写响应处理，支持部分分及选中项反馈。XSD 检查结构，另用独立读取与手算的全组合分数核对意义。尚无特定 LMS 的实机导入记录。[实现指南](https://www.imsglobal.org/spec/qti/v3p0/impl) · [官方 item schema](https://purl.imsglobal.org/spec/qti/v3p0/schema/xsd/imsqti_itemv3p0p1_v1p0.xsd) |

## 样本与权利

随项目交付的博物馆数字化题目、错误示例和修复稿均为本项目原创。Moodle 的外部测试夹具由 Moodle 项目按 GPL 发布，验收脚本从本地指定路径读取原件，散列锁定版本。1EdTech 示例包内含另行署名的 Cambridge ESOL 原题与图片，本项目只记录核验结果。官方模式文件存于外部缓存，仓库内的清单记录下载地址和 SHA-256。[Moodle 许可](https://github.com/moodle/moodle/blob/MOODLE_405_STABLE/COPYING.txt) · [模式文件散列](../tools/schema-lock.json)

| 外部原件 | 查阅时 SHA-256 |
| --- | --- |
| Moodle questions.gift.txt | ace35246c0f563bfdf9926d2e14a226fcb8fc520a5c76e75ba31497636c08887 |
| Moodle GIFT format.php | c3ad7527e092eada8ca3529eee63e3aad1082ee314b645acd2a4ff038b5feece |
| Moodle multichoice question.php | 1471907c5f9499287a3c1af5a92c3ba605d0cf346010f52cb3f09c914277164d |
| 官方 simple.zip | a68606dc5ee0c4b421e4cd802572aabd26ea0f0c23dcba744198f7543ee17446 |

2026-12-03 又核对了 CitoLab 的 npm 发行包 9.6.2。先用发布的 SHA-512 验证 tarball，再从其中提取浏览器模块。观察其真实 choice 组件、交互 validate、processResponse、SCORE 变量及 modal feedback 的 dialog。单选、判断题和多选分别用实际点击提交。包内仅保存独立编写的调用工具与运行报告，第三方模块使用者可按选择获取到本机缓存；对应版本与代码散列见[播放器报告](player.json)。[npm 发行版本](https://www.npmjs.com/package/@citolab/qti-components/v/9.6.2)
