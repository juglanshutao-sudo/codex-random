# 为什么把每一条边都写出来

程序语言学习者可以手算标量的链式法则。遇到一个中间量同时出现在两个分支，或者一行偏置被广播了多次时，最后一行梯度很难说明究竟哪一步算错。这个实验把操作数的每一个位置作为一条边，保存该边的原始贡献、沿哪些轴求和、对目标节点的累计结果。学习者可换输出余切量，观察同一张图上的另一种加权目标。

## 开发前固定的实验

问题是同一套局部反向规则能否同时处理重用、秩提升和单例维广播。自变量为输入形状、图的重复边和分叉、输出余切量和输入扰动方向。先用整数矩阵上可手算的线性和二次函数作为准确值基线，再用固定随机数的非线性模型与逐元素显式公式核对。对磁带得到的内积和仅前向求值的中心差分作独立方向检查。整数例要求精确一致，显式公式要求误差低于 1e-12，普通尺度中心差分容许 1e-7 加 1e-5 倍参考值。重复回放混入旧的梯度、丢失重复边、广播错误或非法形状被默许都构成失败。

V0 最大不确定性是广播归约和共享假如同时发生，贡献能否被辨认。V1 承诺用可重新载入的 JSON 描述有序图、在 CLI 替换种子、打印全磁带与核验结果。高质量方向是把任意可选输出的线性化也做成可检查的对象。负责人 P14，Python 与 NumPy 即可在本地运行。

## 2026-12-01 实读参照

- micrograd 的引擎源码中，加法和乘法向两个操作数分别增加梯度，backward 按拓扑逆序遍历。它把标量的局部规则写得很短。本项目用可复用的命名张量节点和逐操作数记录来展示同一机制。仅阅读源码，没有运行 micrograd。[engine.py](https://github.com/karpathy/micrograd/blob/master/micrograd/engine.py)
- NumPy 手册的 General broadcasting rules 和 Broadcastable arrays 具体展示了尾轴对齐与两个方向的扩展。我们的反向记录要指明缺失前轴以及本来长度为 1 的轴。与 NumPy 全部数组能力相比，输入只支持 JSON 可表达的实数矩形数组。[Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html)
- JAX Autodiff Cookbook 的 Checking against numerical differences 给出随机方向的中心差分；VJP 章节讨论通过输出余切量投回输入。这里选择把方向、种子和容差保存进可重放材料。JAX 还能组合变换形成高阶导数；我们只追踪一阶。仅阅读教程，未安装或调用 JAX。[The Autodiff Cookbook](https://docs.jax.dev/en/latest/notebooks/autodiff_cookbook.html)
