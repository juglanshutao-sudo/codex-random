# P08 · 字体子集校样 · 独立工作流复核

目标为字体发布测试人员查找子集引起的塑形退化。项目 glyph-proof--891262b57f--p08，提交 `7a392e184db5d024fac668ad84e8b4296b7b9ada`。审查者 `/root/review_workflows`，未参与项目实现。2026-12-01，Linux，Python 3.12.14、HarfBuzz 10.2.0、FontTools 4.61.1、Chromium 156.0.8078.79、Playwright。按 git ls-tree 中的 blob 哈希逐个核实源码与素材，独立复本运行。

**盲看记录**。首次只看 evidence/screens/desktop.png 与 narrow.png，在任何 README、设计说明或代码之前写入 p08-blind.txt。source.ttf 指向 lost-liga.ttf，立即可见五条中有一条异常，fifi 的左右图有共同基线与分开的标签。两个 fi 的位置分别对应 [0,2)、[2,4)，区域说明、方向、语言、开关与底部引擎版本清楚。375 像素宽下两列保留，范围列表与脚注能换行，焦点框和文字给出了颜色以外的状态提示。当前例子的全部字符都染红，HTML 中无法直接读出数值前移量，需要配合 JSON 深入诊断。此项属于诊断深度观察。

随后阅读 audit.py、shape.py、report.py 的 TTFont 加载、HarfBuzz 整形、簇边界、轮廓/位置比较和 SVG 导出。两次执行 `python -B audit.py examples/source.ttf <candidate> examples/phrases.tsv <new-output>`，候选 equivalent.woff 得到 `5 phrases, 0 blocked` 且退出 0；lost-liga.ttf 得到 `5 phrases, 1 blocked` 且退出 1。两次均有 proof.html 与 report.json。独立用 FontTools.scaleUpem 将源字体设计单位整体放大两倍，包括轮廓和度量，再经上述入口运行仍为 5/5 通过。`python -B -m unittest -v` 得到 8 tests OK。

用 Playwright 对刚产生的 HTML 实际操作。受管理浏览器禁止 file: 导航，遂仅开放本机 HTTP，并拦截一切非该 loopback 地址请求。在 375、1200 两种视口，分别用 Tab、Space、Enter 选择差异与展开详情，恢复全部，计数均为 5→1→5；六条实际 SVG 路径，两条差异分别为 `[0, 2) fi · 簇结构、轮廓、前移` 与 `[2, 4) fi · 簇结构、轮廓、前移`。两种宽度均无横向超出、无页面脚本错误；通过样例中的仅看差异显示空状态。两张独立实际截图已保存为 p08-reviewed-375.png 与 p08-reviewed-1200.png。

**OPEN，命令行失效分类**。复制 examples/source.ttf 时截断至前 50、300 和 700 字节可模拟交付字体文件传输中断。将其作为候选经公共入口运行，50 字节返回 1 并打印 `struct.error: unpack requires a buffer of 16 bytes`，300 和 700 字节均返回 1 且打印 `AssertionError`。三次均没有 HTML/JSON。故 CI 收到本应代表“已生成报告且存在塑形差异”的状态码，却找不到交付报告。7 字节、无效 TSV 特性 `liga=1,liga=2` 的控制样例则均正确返回 2。建议在解析字体的边界将这些库解码异常转为输入失败，增加截断中段的 CLI 测试，保留正常的 0/1 状态码。

视觉和实际整形主链路复核通过；输入失败的状态契约须作者修订后复验。边界评估限定在静态 TrueType 与已声明的 WOFF 包装，未测试 WOFF2 或所有书写系统。
