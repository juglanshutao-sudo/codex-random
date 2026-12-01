# P12 首见盲评

在任何说明、源码、运行产物之前，独立用 view_image 查看了以下两张原始交付图。

- /workspace/lab-a93e6c/ink-neighbor--a93e6c--p12/evidence/desktop.png，SHA256 473a74af8bfff5ebbc2a28f9494a66f510a8a7ce0cf86e754331d05306d803a6
- /workspace/lab-a93e6c/ink-neighbor--a93e6c--p12/evidence/mobile.png，SHA256 1a1766ae5ed66e2345874d0450141c6665f555848c1db867d7ac2d405eb1d8be

第一步可选 specimen，或点击 Open an image 检查自己的数字。桌面当前参考 8、预测 1，即使 98.3% 也错收，最近五个训练样例四个为 1。手机换成 91.1% 的 8，参考也为 8，文字明确低于 94% 阈值所以复核。原始 8×8 像素、分类、分数、距离、邻居可沿视线次序读出。两图不是同个样本，跨端无法直接追踪同一决策。桌面解释提到通过两个阈值但不显示阈值具体值，亦没有把行 3 列 4 在输入图中标出；手机邻居编号和距离很小且卡片长得相近，肉眼不易区分细微差别。上传按钮右侧小框符号不易辨认，但按钮字义清楚。
