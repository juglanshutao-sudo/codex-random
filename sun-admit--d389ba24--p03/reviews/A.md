# A 独立评审 · 太阳能节点准入

评审者 `/root/review_a`，未参与实现。批次 `20261201-d389ba24`，V1 `11444a2274abc611b71e03772b61dcdacc522e62`。通过 git archive 将固定提交提取到独立临时目录，在对应项目目录运行。环境为 Linux，默认 Python 3.12.14。

原问题适合用成对的即时任务流检验。主条件为闪云、四日、3600 mJ，与贪心相比，掉电分钟必须减少且服务率损失不超过 5 个百分点。固定储备使用独立的 8 个训练种子，24 个主实验种子用于同输入重放。实测天空只有一个 UTC 日。相同天气下改变请求种子可以估计负载变异，无法估计跨天气、季节或设备的变异。

Hsu 等论文的目标包括能量中性与应用效用，并用原型采能数据和完美预知界比较。当前仿真记录立即过期任务、停机与理想储能收支，并未测量硬件能耗。工作量、输入范围及指标与出处能区分。[Hsu 等，Adaptive Duty Cycling for Energy Harvesting Systems](https://www.microsoft.com/en-us/research/wp-content/uploads/2006/01/hsuISLPED06.pdf)

```sh
python -m unittest -q
python study.py --out ../p03run
cmp ../p03run/paired.csv evidence/paired.csv
python sunadmit.py --weather boulder --policy budget --seed 100 --ledger ../boulder-review.csv
```

5 项测试通过。864 次重放，固定储备为 0.8、0.8、0.4。配对表字节相同。主条件的均值为 −2597.58333 分钟、−3.22632 个百分点。Boulder 的单例有 818 次请求、353 次获准和 0 分钟掉电。make_trace 的首时刻为合成 06:00、Boulder 本地 17:00，初始储量均为一半。启动相位影响短重放，尤其是在日落前开始时。

A03。README 开头把任务表述为“可推迟运行”，每个请求在代码、协议与实际账本中严格于到达分钟过期。延迟执行会改变效用、可用性及队列，不能套用这些数值。请负责人 /root/p03 更正任务场景，并在观测天结果旁注明初始时刻和单天限制。初始储量敏感性可作补充。V1 主假设在指定合成条件成立，场景描述待复验。
