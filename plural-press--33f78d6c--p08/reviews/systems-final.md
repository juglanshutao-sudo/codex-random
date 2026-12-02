# P08 Plural Press · V2/V3 独立关闭复验

审查人 `/root/systems_review`，未参与实现。以 git archive 导出冻结提交 `22dd32bcb9fc732e644ae51fdefdb51597a1411d`。Linux、Python 3.12.14，实际 GNU gettext-tools 0.23.1。在 V1 使用过的完整 Git 德语目录与两份最小宏反例上，S08-1 已关闭；保留 GNU 宽松行为并增加可选内容检查，S08-2 已关闭。

Git v2.49.0 的德译源 SHA-256 为 51f0bc551a578b02f2cf8b59dd586afb3667fdae2a8f54ed99f6617103f75297。工具检查 2,281 个标记条目、2,335 段译文，零诊断。GNU 产生可读的 MO，实际查询 Huh (%s)? 得到 Wie bitte (%s)?。旧宏反例中原文与译文同为 PRIuMAX 时两种 CLI 均返回 0；译文字段改为 PRIdMAX 时均返回 1，本工具准确指出第 3 行第一个参数。另造含位置重排、动态宽度精度及多行译文的 PRIuFAST16，分别只改宽度、符号以及 FAST/LEAST 系列；三例双 CLI 全部拒绝，结构化诊断均指向译文第 5 行、原文第 3 行、参数 4。

重放 V1 的用户名称案例。单数槽丢掉姓名时，默认与 GNU 均返回 0；开启 `--keep-singular-arguments` 后返回 1 并报告第 9 行的第一个参数。保留姓名时三种调用都通过。原文单数与复数参数类型冲突时，默认保持 GNU 行为，严格策略定位到第 7 行的原文签名。严格模式限于能证明只用于一个对象的复数槽，无法自动推断全部语言规则或译文含义。

项目 17 组测试通过；另实际运行整库实验及 2,688 条的宏矩阵，84 种宏、141 个受控变更与 GNU 逐项吻合。独立入口为 `python -B /tmp/33f-reviews/systems/final_probe08.py`。项目命令为 `tests/catalog_experiment.py --git-catalog /tmp/pp-de.po --msgfmt /tmp/pp-gettext/usr/bin/msgfmt`，GNU 使用已解包的 Debian 动态库。
