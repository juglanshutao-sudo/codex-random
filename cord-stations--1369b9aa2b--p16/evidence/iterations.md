# 迭代与复现

## V0 · 长度精度与反求精度

先用手算的非均匀直线和共线回折测试。运行 `python evidence/v0.py` 可重建 [原始值](v0.json)。在整段长度已知为 8 的直线上，比例法定位 1 单位站距仅走了 1/64。二等分得到精确参数 1/2。回折路径的端点弦长是 0，但中点分裂后的两弦之和是 3/2。V1 的单独总长预算和按前缀反求源于这两个失败模式。

## V1 · 可复现的完整里程表

- `python -B cord.py examples/hem.json --json examples/hem.receipt.json --svg examples/hem.svg` 输出 378 叶，8 站获证，1 站越界。总长区间约 [140.98672961, 140.98794981] mm，全宽小于 0.001221 mm。
- `python -B verify.py > evidence/v1-reference.json` 通过 7 组、24 个站距、50 位速度积分与独立二分交叉验证，检查真总长、参数、位置与见证残差。叶数依次为 15、12、78、30、2、102、1。末组耗尽预算，包含条件位置回执；源码另有可解析边界、反向和缩放断言。
- `python -B -m unittest -v test_cli` 通过 5 项测试，含真正的 CLI 双文件输出、无效文件退出状态、预算和格式错误。
- 产品 cord.py 的 SHA-256 为 `a65aed406300645e1b566cf627a719ae8bfcb55a2e0f077a6a3c873ee5f9236e`。独立积分脚本 verify.py 为 `561a893f15415f13459d68e28354fb4f34c98400f260c46567e289c0b82b1003`。
- 已知范围：候选区间宽度由空间精度决定。非常接近未知总长时可能只得到条件界。原始 JSON 是证书，打印图为缩放示意。

## V2 · 输出对恢复

独立审查在 V1 冻结版本 6835a929a36601926883e9ddea3295e0d96b9bbc 发现同名目的地与半成品。复现时同名调用退出 0，最终文件以 JSON 的左大括号开头；第二目的地没有父目录时退出 2，第一个 SVG 仍存在。

V2 增加真实路径与文件身份检查、同目录锁、完整预写、原件备份、逐项替换及逆序回滚。重跑同名、硬链接、符号链接、覆盖输入、缺父目录，以及注入第二次替换故障。分别用“首次生成”和“覆盖旧图”校验；正确输出与 V1 逐字节一致。运行 `python -B -m unittest -v test_cli test_outputs`，结果 [11 项通过](v2-tests.txt)。V2 两个源文件 SHA-256 各为 `1726bb0cd5dc705f492fd0c2660cd4b932ef02e0aa63386a910c0eff9b1a6784`（cord.py）和 `23a6b9eccbf7f740301fc52ab410de517b356ae9b7fb431e59e58fc28d1ccf78`（outputs.py）。

## V3 · 单独交付给复核者的几何证明

V1 回执可以描述区间，第三方若只拿到保存的数值，需要重走整个求解器或拿积分作抽样对照。V3 增加可选的两层叶深证明与单文件核验器。样本证明为 1608 字节；含原文件字节指纹与各段细分深度。核验器无需加载生成器，使用幂基求值和端点切线重建全部子段，对平方根界、参数、位置、误差与退化状态作精确有理重算。V1 的原始 9 站回执本身保持逐字节一致。

- 使用 `python -I audit.py examples/hem.json examples/hem.receipt.json examples/hem.proof.json`，得 378 叶 / 9 站通过。隔离目录仅放核验脚本和三个数据文件也通过。第 2 站改参数、前缀或位置框后均退出 2，报告精确字段路径；[原始输出](v3-audit.json)。
- `python -B -m unittest -v test_cli test_outputs test_audit` 通过 [18 项自动化测试](v3-tests.txt)。篡改验证含 11 种回执变更、错位或缺块等 5 种划分错误、错源文件。拒绝重复 JSON 字段。平面尖点在比例 10⁻²⁴、1、10²⁴ 下使用同比例绝对容差，核验器在预算 1 时都接受真实粗界与尾部未定状态，在充足预算下接受已证明的状态。另测跨零长段的三段边界解。
- `python -B verify.py` 的 50 位积分、24 个查询与 V1 保存的原始结果逐字节相同，SHA-256 为 `c269ee233f94b78468b0ad0708d9541ef5bea4dc69b53462ecfacf8d80f97fb1`。三种打印图与 JSON 写入别名回归也通过。
- 最终源码 SHA-256：cord.py `ecf6020876eb76ea5c51c5c234106b6bb2b768f9a4c2fef79ec715f1293ffcfe`；audit.py `a58a0174c665cd5b6c75a2764f51c694b7ecae36b1355d4149509a23938ccba2`；outputs.py `23a6b9eccbf7f740301fc52ab410de517b356ae9b7fb431e59e58fc28d1ccf78`。历史回执 SHA-256 为 `c07ee161769235fbcbd0fb8fa832b298eb18f09ad06e9f040afac4fa6ebfb901`。
