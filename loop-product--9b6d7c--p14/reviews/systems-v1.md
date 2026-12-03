# 闭圈乘法 · 独立使用评审

20261202-9b6d7c-P14，评审人 /root/review_systems，无实现参与。提交 `1cf82a43e4ae43cc4bc8b6ddd03d7dfecf546634`，项目树 `1cf189e40ae9086bc7cf3fcadfab67bca0f574a4`。核验 20 个 Git blob 后在隔离副本操作。Linux x86_64、CPython 3.12.14；本评审的额外矩阵对照使用 NumPy。

## 使用与反证尝试

- `python -B loop.py --input examples/first.json` 重现 evidence/first.txt。左式最后一次接缝沿 U3、L1 返回 M1，右式没有内圈，配对相同而指数分别为 1、0。双圈例的两个圈各有两条边，长圈例为 U3、L2、U4、L1。交叉例和宽度 1 的 e1 都返回退出码 2。
- `python -B -m unittest -v` 八项通过。`python -B verify.py --out rebuilt > summary.json` 重新生成的 summary.json 和 rebuilt 的三份文件逐字节匹配 checks.json、basis.json、products.csv、triples.csv。枚举范围为 n≤4，共 226 个二图和 2,878 个三图。V0 单独复跑，原始四例 JSONL 逐字节相同。
- [tl_review.py](tl_review.py) 使用颜色约束作独立预言。给每个边界点赋两种颜色之一，弧两端相同则允许该赋值。对生成元构造传递矩阵，按词序做矩阵乘法并求和消去中间颜色，每个内圈有两种着色。再从实际 CLI 保存并重新打开的证书构造末图矩阵，乘 2 的累计指数次方。运行 `python -B reviews/tl_review.py`，种子 94014，宽 2 到 5，词长 0、1、2、5、13、17，共 24 个完整矩阵逐元素一致。参数取 2 用于此项独立检查，通用指数另有内圈证据。
- 审阅 algebra.py 与 loop.py，接缝边按独立编号保留，同端点的两条边能表示一个二边圈。遍历先取外端、再取未访问接缝弧，全圈逐条计入结果。矩形边界次序和收到错误输入时的定位与说明一致。Sage 的 TemperleyLiebAlgebra 示例直接给出二阶基图五次幂的系数为四次幂，本项目主例使用相同乘法约定。[Sage 图代数文档](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/diagram_algebras.html#sage.combinat.diagram_algebras.TemperleyLiebAlgebra)

首轮意见：接受该冻结版的普通项目核心契约。此次正常操作和自造对照未发现错误。更高阶数与任意长词未穷举。
