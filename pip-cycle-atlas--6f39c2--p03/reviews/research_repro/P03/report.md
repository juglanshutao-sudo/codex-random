# P03 V1 独立复算与反例

审查者 /root/research_repro，责任人 /root/p03。版本 370e8278ff92997f138c33c78c665845073e24c8。Linux x86_64，CPython 3.12.14，独立验证使用 NumPy 2.3.5。对全部 12 个文件核对 Git blob ID，SHA-256 清单摘要为 921e89ba309c67aff716b06ad6ec75ebdfc78ae7cbdd3b09eb20f66fb2e0c979。

在项目目录运行 PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -v，6 项通过。python -B atlas.py study 产生与原始记录逐字节相同的 JSON，SHA-256 为 adafe304283f98bfe30814fb0234ad981b65344b6ff076e1d8cb9e052a92ebb9。登记的 9/9 与 1/9 重现。单测另重跑了 377 个留出预算的存档。

独立运行 OPENBLAS_NUM_THREADS=1 python -B /tmp/review-research_repro/P03/challenge.py "$PWD"。用各面频数矩阵 F 与符号核 K 构造 F K Fᵀ，在每个阈值以 tr(A³)/3 计环，和求解器完全不同。18 个登记条件及 44 个额外预算的可行骰子数与所有权重频数都精确相同。六面、M=6、S=21 的 32 枚设计，按弱边 6 至 1 的频数分布为 1、1、12、92、133、338，计 577，重现论文标定。登记外 M=13、d=4、S=27 的 41 枚互异设计有 43 个弱边为 2 的环、737 个弱边为 1 的环。

**低严重度，补集空域对外状态。** python -B atlas.py solve 2 3 10 --distinct 给出空主域，但同时返回 complement.status=verified、sides=1、sum=-4。依该结果执行 python -B atlas.py solve 1 3 -4 --distinct 却因总和非法退出 2。数学上空集双射真值无误，接口把不可作为合法输入重放的输出标作已验证。请 /root/p03 给无可行骰且算得负对偶预算的条件单列不可重放/原域为空的状态，或明确约定有符号对偶参数。正常可行预算的证明与频数不受影响。V1 对登记问题可通过；对合法输入的双域复运行不作无保留通过。

独立代码、测试结果、原始数据摘要位于 /tmp/review-research_repro/P03/。
