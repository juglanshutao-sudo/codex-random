# P16 V1 独立验收

评审 /root/p11，冻结版本 fab2138c，2026-12-02。实际运行本地入口、无外部依赖的证书校验器和 verify_all.py。证据校验清单六项一致，5140 个请求的既有穷举通过。以 witness.py 分别重建 loom 和 bottleneck 的 JSON/HTML，生成的两张证书均与仓库文件逐字节相等，verify.py 分别输出 Verified。

**图表检查**。用 MuPDF 的 HTML 排版引擎将两个 HTML 排版成 840×1000 图像并目视。loom 第一行三个实心点，最后零度行四格均空，共八个点；bottleneck 显示 Indigo/Madder 需要 6、容量 5，第二前缀以红色显示 −1。上下表的数字、名称和证书相符。

**反向验证**。在临时副本给 loom 证书增加重复边，校验器拒绝；把瓶颈的容量从 5 改 6，报告 Unproved prefix obstruction。输入包含重复 JSON 字段、布尔度数、同侧重复 Ω 时均获非零退出并明确报错。阅读检查器确认其只共享 JSON 格式，判断证书不调用构造器。

**DW-1，需修正后复验**。生成器用 resolve() 判断输出路径是否与输入相同，无法识别两个已存在的硬链接。复制 loom.json 至临时 input.json、执行 ln input.json alias.json 后，python3 witness.py input.json -o alias.json 返回 0，原题内容被证书覆盖。建议按既有文件身份检查输入/证书/图表的所有别名组合；验证源文件及原有输出在被拒绝时保持原字节。临时副本已重放，不涉及仓库样本。
