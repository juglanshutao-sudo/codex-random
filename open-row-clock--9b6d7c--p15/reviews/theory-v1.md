# P15 问题与文献独立评审 · V1

评审人 `/root/review_theory`，2026-12-03。冻结提交 `1cf82a43e4ae43cc4bc8b6ddd03d7dfecf546634`，项目树 `858d29b6a0586345cb74f6a8363614bdcee110fb`。Linux x86_64，Python 3.12.14。按 git ls-tree/逐 blob 校验导出独立临时目录 /tmp/theory-late-9b6d7c，以下命令在相应项目副本运行。

## 原问题和文献

V0 承诺在同一组带到达时间、成本固定的有限只读输入上，同时观察老请求等待增加和末次完成提早。若任一方向相反，具体猜想就会被推翻。开放行跨空闲存留，到达恰在派发拍时先入队，服务途中不可抢占，尾部无强制预充电。论文讨论同银行请求中老的行命中优先、较早的未命中可能因此更晚获得服务；另讨论通道级调度、DDR 时序与跨核干扰。Ramulator 的 FRFCFS 比较就绪性，PriorHit 还考虑是否命中打开行。gem5 的选择逻辑同时使用命令可发时机与行状态。三项材料均符合项目把第二策略称为「开行命中优先」的处理。硬件测量、最坏延迟界与课堂学习成效都超出这些合成数字可支持的结论。[Kim 等，§II](https://people.inf.ethz.ch/omutlu/pub/bounding-memory-delay-in-multi-core_rtas14.pdf#page=3) · [Ramulator 固定源码](https://raw.githubusercontent.com/CMU-SAFARI/ramulator/214f635845214adf030367939655d172ef0fed5f/src/Scheduler.h) · [gem5 固定源码](https://raw.githubusercontent.com/gem5/gem5/9d368896ce119c17e1289dcbb18f33624724b843/src/mem/dram_interface.cc)

## 复验与新的边界

运行 `python -B verify.py`，11 项通过，包含 516 组小工作负载。`python -B evidence/sweep.py > rerun.csv` 与冻结 arrival-sweep.csv 逐字节相同。A1 在第 3 拍到，命中优先使 B0 等 3 拍、于第 9 拍完成全部请求；仅将 A1 移到第 4 拍，B0 等 2 拍、全体于第 13 拍完成。再用 `python -B clock.py examples/hot.json --json > hot.json` 与 `python -B tickcheck.py examples/hot.json hot.json` 重开轨迹，6 项请求、两策略的起止均吻合。

初版热点例中少做命令与较早完成同时出现，但开放行与未到达请求可把两个指标分开。独立构造同一份输入，按次序列 A0@0、B0@1、A1@2、B1@2、A2@3、A3@30，行由首字母指定，成本保持 ACT/PRE/RD=2/2/1。用上述 CLI 与 tickcheck 重放。FIFO 的命中、命令、结束分别为 1、15、31；命中优先为 3、11、35。第一批分别在第 23 拍和第 11 拍结束，空闲时分别保留 A、B。A3 都在第 30 拍无等待开始，实际响应为 1 与 5。可将“命中增加仍可能更晚结束”加入可编辑实验，并列忙碌拍数与空闲拍数帮助读者解释。原有热点示例和有限工作负载结论通过。
