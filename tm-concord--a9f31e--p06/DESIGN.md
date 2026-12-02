# TM Concord · 双语先例检索

20261202-a9f31e / P06 · 独立负责人 P06 · tm-concord--a9f31e--p06。登记序号 198。本项目供接收旧翻译记忆、需要核对产品术语译法的译员使用。给定本地 TMX 文件、查询和两个语言标签，返回原译对、相似度依据及可在原文件中重新定位的 TU/TUV 坐标。结果可以交给编辑者人工选用。

## 需求与参照

2026-12-01 查阅以下使用流程与格式规范。

- OmegaT 用户手册的 “Bridge two languages” 展示译员按语言方向查阅已有 TMX、将参考译文显示在源文本旁的实际工作流。采用显式的源与目标选择，另外提供跨文件、离线、只读查阅和带出处的导出。[OmegaT 手册](https://omegat.sourceforge.io/manual-standard/en/chapter.how.to.html)
- Translate Toolkit 的 pretranslate 使用最低相似度门槛和既有翻译记忆找回可复用片段。此处用公开的字符三元组分数排序，并让译员查看原译对决定是否采用。门槛是检索政策，不代表翻译正确的概率。[Translate Toolkit](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pretranslate.html)
- 查看 TMX 1.4b 规范中 seg、sub、ph、bpt、ept、hi 的示例和 TUV、srclang、tuid 的含义。搜集原译对时保留正文与 tail，隔离 native code 与嵌入子流，在结果中保存实际对应的语言和序号。[TMX 1.4b](https://www.ttt.org/oscarStandards/tmx/tmx14b.html)

以上资料证明了翻译记忆复用工作流。离线 CLI 是否节省具体团队工时是推断，未做访谈计量。

## 核心难点与验收

1. 标记代码和正文混合时，正文和标签后的文本均能找回，标签实现代码不能成为命中。验证跨标签单词和嵌入子流。
2. 每个译文必须来自同一个 TU。缺失语言、重复 tuid、变体顺序和反向查询均不能串对。使用文件路径、1 起 TU 和 TUV 序号，保留原 tuid 及来源属性。
3. 精确短语支持 Unicode 大小写和空白归一；近似检索提供确定排序与可调整门槛。依据原 TMX 独立复核导出中的原译对。大文件顺序处理，并控制候选保留数量。
4. 输入有误时，已有导出应完好；有错、无命中和成功搜索有不同状态。交付可离线执行的 CLI、原创建模样本、实际项目样本验证、重跑步骤、JSON/TSV 导出及评审记录。Python 3.10+ 标准库。
