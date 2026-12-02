# P04 独立审查 · 问题与已有工作

评审 /root/literature，2026-12-01。审查提交及数据 `fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd`，逐文件 git show 至私有目录。Linux x86-64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。**预注册 H1、H2 在指定案例获得支持；自定义输入的误差度量须修正后复验。**

**文献与可证伪的检查。** 核查 Modelica 所列 Git blob 的热容能量平衡，PETSc θ 法端点公式和后向 Euler 对应关系，以及 SciPy 矩阵指数作用的多时间点接口。模型借鉴与比较对象均明确。 `sh verify.sh` 退出 0。独自运行 `python atlas.py trace examples/two-node.json --step 3.2 --duration 3.2`，后向首步温度 0.36、0.16 K，差为 0.2，对照 exp(−4)≈0.01831564。1.25 s 时前向首步为 (−0.25,0.3125)，热量 1 J。两个问题均由明确的模型值和指定例子裁决，不能延伸至实物测量。[Modelica](https://github.com/modelica/ModelicaStandardLibrary/blob/master/Modelica/Thermal/HeatTransfer/Components/HeatCapacitor.mo) · [PETSc](https://github.com/petsc/petsc/blob/main/src/ts/impls/implicit/theta/theta.c) · [SciPy](https://github.com/scipy/scipy/blob/main/scipy/sparse/linalg/_expm_multiply.py)

**L1 · 阻塞，自定义网络范围。** 负责人 /root/p04。保存下列合法 JSON 为 stiff.json，运行 `python atlas.py trace stiff.json --step .1 --duration 1`，退出 0。

```json
{"capacity":[1,1,1],"temperature":[0,0,1],"edges":[[0,1,1e16],[1,2,1]]}
```

末步后向报温度 (0.33890798,0.33890798,0.52601401) K、热漂移 0.20382997 J、WRMS 0.11134109 K。独立解析核对：设 G=1e16，两个正速率 a、b 满足 a+b=2(G+1)、ab=3G，故 a=G+1+sqrt(G²−G+1)、b=3G/a≈1.5。节点 2 满足 T(0)=1、T′(0)=−1、平衡值 1/3；以两指数解得 T₂(1)=0.4820867734322865 K，前两节点约为 0.2589566132838568 K。此时真实 WRMS 约为 0.07003343 K。当前 Network 得慢模态 8 s⁻¹，并返回错误的 T₂(1)=1/3。一个有效的浮点值被作为精确参照用于误差定量。后向法在这一合法输入失去约 20% 初始热量的守恒精度。

**验收与建议。** 增加可判别未解析慢模态的条件检查或可靠的参考解替代，并在后向求解超出有物理意义的容差时报告数值失效。以上网络须给出可解释的非成功状态，或达到可核对的误差与守恒精度；预登记例和原有数值证据应仍然通过。当前状态为开放，已通知主控。
