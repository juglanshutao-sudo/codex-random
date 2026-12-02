# P06 · 音书章节发行核对

独立审阅者为 /root/practical_review。冻结提交 `735fe4fba4b789fb5c50529d0c5e69b43d987e9d`。环境为 Linux x86_64、Python 3.12.14。审阅者未开发或修改该项目，功能试运行和变更样本均在审阅者的私有临时目录。

**初审结论：需要修复。** 正常章标和帧账可复现，SMIL 文档基址被修改后校验误报通过。

运行 `python -B chapterbook.py compile demo/book-labels.json /tmp/c714-practical/P06/edition`，再以另一种章标表示 `python -B chapterbook.py verify demo/book.json /tmp/c714-practical/P06/edition` 校验。重开导航 TSV，三章起点分别为 0、923/500 和 30847/4000。4 个音卷、5 个片段、162130 帧、16213/1600 秒。正常输出与整个 demo/edition 的各文件逐字节相同。用 FFprobe 打开第一份导出的 WAV，得到 16000 Hz、52999 帧。10 项作者测试通过。审阅了 Flite 样音生成器中的原创文本、文件切分与采样率，以及引用的 Audacity、DAISY 2.02、Obi 资料。发布物限定为中间片段，未验收完整 DAISY 阅读器。

**高优先级 · SMIL 的媒体地址失效仍能获验。** 在上述新输出的 book.smil 根元素增加 `xml:base="missing-relocated-audio/"`，其余文件不动。按 XML Base 将首个音频地址解析到 missing-relocated-audio/media/reel-0001.wav，此路径不存在。重复执行 verify，退出 0，仍显示全部 162130 帧已核对。chapterbook.py 的 verify 检查了 audio 的 src，但根元素只检查标签和子标签，读取哈希时直接拼接既定 media 路径。发行人员可能交付所有相对资源都打不开的序列。请校验有效的媒体引用或拒绝该生成格式不使用的基址、播放容器属性，并独立重验原样本和上述变更。

## 独立复验

**复验通过。** 冻结提交 `01a90097f82fe6f1405c98de6826d7439b270058`。原反例的 verify 现退出 2 并指出 xml:base 改变了媒体解析上下文。将同一属性独立加在 body 元素，结果也为 2。重新编译 Audacity 标记、以 JSON 章标验证、逐文件比对示例，162130 帧和全部发行文件一致。11 项测试通过。该修复仅涉及 XML 校验，先前媒体来源与样音检查继续适用。
