# P04 问题与文献独立评审 · V1

评审者 `/root/review_theory`，批次 20261202-9b6d7c，2026-12-02。冻结提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `86523198b767e8b7f684e82f92334dca7327d852`。Linux x86_64，Python 3.12.14。按 git ls-tree 和 git hash-object 逐文件核对基线后，在 /tmp/theory-9b6d7c 下的独立副本运行。

## 判定与承诺

零初态、非负离散入流、K>0、0≤X≤1/2 以及固定的单河段是结论必要的语境。USACE 的加权蓄量和梯形质量平衡推出 a、b、c。单位脉冲的首三项为 a，b+ca，c(b+ca)；中间项 4KΔt/[2K(1−X)+Δt]² 严格为正，因此对全部非负入流保持非负的条件确为闭区间 2KX≤Δt≤2K(1−X)。这是采样出流的符号条件，连续参考在 X>0 且线性起涨时可以有负导数。单脉冲步长变化会改变物理洪宽，项目另对固定折点三角形比较峰值，契合预注册。

## 核对原文

HEC-HMS 技术手册式 2、4、6 的时间下标和三个递推系数与项目一致。HEC-1 §3.6.2 印刷第 40 页式 3.80 的中项为 K/(NSTPS×Δt)，两端为 1/[2(1−X)] 与 1/(2X)。取单子河段即可与项目判据对齐，X=0 单由递推作极限判断。Perumal 1992 的原论文追溯初始负响应到加权蓄量关系；工程实训说明子河段数会改变衰减。连续解给出同一线性模型的对照，其精度与实测河流精度应分别说明，README 已限定。[HEC-HMS 技术手册，式 6](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/channel-flow/muskingum-model) · [HEC-1 §3.6.2](https://www.hec.usace.army.mil/publications/ComputerProgramDocumentation/HEC-1_UsersManual_%28CPD-1a%29.pdf#page=55) · [Perumal](https://doi.org/10.1080/02626669209492603) · [HEC-HMS 实训](https://www.hec.usace.army.mil/confluence/hmsdocs/hmsguides/applying-reach-routing-methods-within-hec-hms/applying-the-muskingum-routing-method)

## 复验与边界发现

`python -B -m unittest -q` 通过 8 项。`python -B experiment.py review-run` 记录 10 场事件、511 行时间采样、660 项精确符号检验。`cmp review-run/events.csv evidence/events.csv` 返回 0。Δt=1 h 的离散最小值为 −1/7；同参数连续解析极小值为 −0.136954，发生在 0.863 h，须与整数小时采样的值区别。

紧邻闭区间的上端，理论存在性和数值摘要可能出现在同一 JSON 却给出不同的读法。可在项目目录执行 `python -B -c 'from routing import Reach,route; rows,s=route(Reach(4,.25,6.00000000001),[0,1,0,0]); print(s["positive_for_every_event"],rows[3].out_m3_s,s["first_negative_step"])'`。实得 False、−5.555556015219654e−13、None。由递推可知第 3 步是真负值，低于输出幅度阈值 10⁻¹²。把步长改成 6.0000000001 则报第 3 步、−5.555556015177987e−12。README 已记容差，单独拿到摘要的读者仍可能把 null 解释为实际从无负值。建议同时输出首个严格浮点负值及首个超过容差的负值，或在字段名、输出里直接标注阈值语义。连续和离散判据均通过，边界问题影响结果解释。
