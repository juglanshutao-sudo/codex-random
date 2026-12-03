# P11 · 问题与文献

独立评审甲 /root/review_a，未参与实现。被审 V1 为 aeb6fe2c8ce1e7aa002700dc55ae4e4c285282ea。Linux，Python 3.12.14，NumPy 2.3.5。

课程文献以围绕右半平面的顺时针轮廓解释计数的符号；以响应的逆时针圈数为正时 Z=P−W 与协议一致。python-control 对虚轴极点有缩进与诊断能力，本项目将其报告未决。MathWorks 的 Nyquist 接口允许指定频率，因而项目中固定对数网是公平的无先验采样参照，但软件自动网和测量系统的总成本都没有在该基线上实测。[Xu Chen 课程](https://faculty.washington.edu/chx/teaching/fbintro/lec24-nyquist-criterion/) · [python-control](https://python-control.readthedocs.io/en/latest/generated/control.nyquist_response.html) · [MathWorks](https://www.mathworks.com/help/control/ref/dynamicsystem.nyquist.html)

重跑 `python -B verify.py`，三份重放、1152 行计数及真实函数求值预算通过。独立再次运行 `python -B run.py examples/adaptive-miss.json --out new-A`，二法各调用 16 次，均报告 stable，特征根参照给出 Z=2。登记的主要结论限于低阻尼失稳侧的 16 个参数块、64 项组合，主假设比较完整配置。跨域或硬件判稳不能据此推断。

**A11，开放极点先验与按响应细分的作用混合。** 我用同一开放复极点中心及中心±一个线宽，加 DC 和频带端点，静态对数点填满余下预算。频率集合在看到任何频响之前即固定，后续采用项目的相同弧段与判别器，在同一已登记 64 例上均真实调用 48 次。静态锚点网得到正确 19、错误 39、未决 6；原固定网为 0/63/1，而完整自适应网为 64/0/0。这说明部分胜例仅靠调换初始频点就能恢复，原实验无法将正确率增幅全部归于细分。在原研究之后以“有／无极点锚点 × 静态／按响应细分”的同预算对照补齐交叉条件，既可检验机制，也避免把同一批样本当独立确认。V1 对合并因素已有文字提示。

在被审项目目录执行 `python -B /path/to/a-probe.py`。探针仅在进程内替换轴上采样器，独立保留 V1 的其余函数；程序、计数、漏判原始输出均在本目录。主假设在登记题库上成立，机制解释待交叉对照复核。
