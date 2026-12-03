# P07 同引辨名室 · V5 独立终审通过

批次 20261202-513aa26c7a，评审人 /root/practical。冻结提交 `c497670799399c27dfac4d7faf62ec416691745c`，从提交导出后测试。环境为 Linux x86_64、Python 3.12.14、Pandoc 3.1.11.1 内置 citeproc。复核 lens.py 的两种解释机制、compare、show、显式 local 入口及 citeproc_render.py 的选集、样式和来源字段。此前两份未通过报告仍保留。

**终审范围。** 默认引擎在两份已发布 en-US 样式上的渲染、解释、修订对照与离线重开通过。此前三篇组的差异和牵连未编辑条目的误报已关闭。首轮严格前缀、J/J. 和 V3 的第二作者粒子原探针均通过。V4 的三书全集、逆序、去掉 b、改动 c 共 8 种样式及输入组合也均与另一个 Pandoc 进程逐条吻合。作者测试 24 项通过，V5 文件摘要校验全部通过。

**记录与重演。** 三篇旧反例中，a 最终为「Lee, Jim Roy, Meer 2020」，c 为「Lee, Jim Roy, Meer, et al. 2020」。把 c 的第三作者改为 Judy Lane 后，compare 只列 c，a 前后完全相同。独立探针另行渲染关闭全部消歧选项的初始样式和原样发布的最终样式，分别对照两端。对 JSON 逐轮检查每个 ID 的前置标签、覆盖集合及变更后的状态。四轮字段解释的终点与处理器相同；这是从可见姓名重建的展示过程，不能当作 Pandoc 内部日志。另造三条「陳」姓书目，程序采用 style-replay；给名开关得到「陳Jane 2024」「陳John 2024」「陳M. 2024」，重放后逐项吻合。两类报告的版本和发布样式 SHA-256 均已确认。

**缺少依赖及历史边界。** 移除 PATH 中的 Pandoc，默认分析退出 2，已有导出逐字节保持。显式 local 模式下，分析和比较的 JSON 均标识 unverified-estimate；无 Pandoc 重开时两者均显示「未经 citeproc 核对」。已由 Pandoc 生成的报告在相同环境仍可重开并显示原版本。V4 的真实旧分析、旧比较以及实际含错误标签的原始回执，也能按原样打开；这类没有 processor 字段的历史报告不会显示 citeproc 核实声明，也不会补算或醒目标注旧引擎。应保留其历史结果的含义，准确标签须用当前默认引擎从原书目重算。这是历史交接显示上的剩余限制。外部对照使用相同的 Pandoc 实现；本结论不扩展至其他 CSL 处理器、其它样式或实稿排版系统。

复验命令在 V5 项目根运行，末条提供从冻结 V4 提取的真实旧程序绝对路径以验证旧档。

```sh
python3 -B reviews/probe-practical.py
python3 -B reviews/probe-final-practical.py
python3 -B reviews/probe-v4-practical.py
python3 -B -m unittest discover -s tests -v
sha256sum -c evidence/v5/SHA256SUMS
python3 -B reviews/probe-v5-practical.py /tmp/practical513v4/projects/author-year-lens--513aa26c7a--p07/lens.py
```

[原反例、回归和摘要实测](replay-v5-practical.txt) · [解释回放与无依赖环境独立探针](probe-v5-practical.py) · [独立输出及旧档重开](probe-v5-practical.txt)
