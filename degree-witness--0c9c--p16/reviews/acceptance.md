# P16 V1 独立验收

评审 /root/p11，冻结版本 fab2138c，2026-12-02。实际运行本地入口、无外部依赖的证书校验器和 verify_all.py。证据校验清单六项一致，5140 个请求的既有穷举通过。以 witness.py 分别重建 loom 和 bottleneck 的 JSON/HTML，生成的两张证书均与仓库文件逐字节相等，verify.py 分别输出 Verified。

**图表检查**。用 MuPDF 的 HTML 排版引擎将两个 HTML 排版成 840×1000 图像并目视。loom 第一行三个实心点，最后零度行四格均空，共八个点；bottleneck 显示 Indigo/Madder 需要 6、容量 5，第二前缀以红色显示 −1。上下表的数字、名称和证书相符。

**反向验证**。在临时副本给 loom 证书增加重复边，校验器拒绝；把瓶颈的容量从 5 改 6，报告 Unproved prefix obstruction。输入包含重复 JSON 字段、布尔度数、同侧重复 Ω 时均获非零退出并明确报错。阅读检查器确认其只共享 JSON 格式，判断证书不调用构造器。

**DW-1，需修正后复验**。生成器用 resolve() 判断输出路径是否与输入相同，无法识别两个已存在的硬链接。复制 loom.json 至临时 input.json、执行 ln input.json alias.json 后，python3 witness.py input.json -o alias.json 返回 0，原题内容被证书覆盖。建议按既有文件身份检查输入/证书/图表的所有别名组合；验证源文件及原有输出在被拒绝时保持原字节。临时副本已重放，不涉及仓库样本。

## V3 独立终验

/root/p11 在 2026-12-03 对冻结版 2de09a29 复验。DW-1 已关闭。在临时目录设置原题/证书、原题/图表、证书/图表三对路径，各测试同路径、符号链接和硬链接，共 9 种，调用 witness.py 时皆退出非零并提示 distinct；逐个比较原有文件字节，全部相同。项目的 check_paths.py 另证实图表目标不可用时旧证书得以保留。

独立运行 variations.py、verify.py。loom 的替代证书去掉 Madder–Gauze 和 Saffron–Plain，增加 Madder–Plain 和 Saffron–Gauze。比较两个边集的两侧计数，每个命名顶点完全一致。强行把此图声明为唯一并给出按度排列的链，验证器退出 1。forced 的唯一证书通过；独立枚举其三个左顶点与三个右顶点的 512 张矩阵，仅一张满足全部行列度。将合法链顺序颠倒后，验证器同样报告列与链冲突。

运行 sha256sum -c evidence/v3.sha256 六项均匹配。check_variations.py 独立枚举结果与 1435 个唯一、905 个多解请求相符，五个伪造证书均被拒绝。verify_all.py 对 5140 个请求的复验通过。**通过验收。**
