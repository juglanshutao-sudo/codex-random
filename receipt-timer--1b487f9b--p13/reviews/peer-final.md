# P13 独立终验 · V3

评审人 P15 负责人。本次审查对象 40e24a965bdadbe1608f49c8a6a0c1e81fe2c627。实测前 `git diff 40e24a965 -- .` 无输出，环境 Python 3.12.14；测试输入、报告输出均落到项目外临时目录。项目源码及归档制品只读。

**初审问题已修复。** 复用 peer-v1.md 给出的 8010 ms 独立脚本，以 `python -B timer.py mixed-final.json` 重跑默认表。1710 ms ACK3 行直接标明在途为 4..4、无采样段、本次确认中重传段 2；1720 重复 ACK 在途与期限均未变；4110 同刻 ACK4 采第 4 段，得到 SRTT 3155/4、RTTVAR 1855/2、RTO 4499 并停钟。重跑初审双 ACK 恰在 1000 ms 的案例仍为 0 次重传，长等待序列仍于 63000、123000 触及/维持 60000 ms 上限。坏 ACK 返回 2，CSV 空期限可解析。命令 `python -B -m unittest discover -s tests -q` 返回 11 tests OK。

**独立 V3 因果反例。** 将下列数据写入 route-final.json，再运行 `python -B timer.py route-final.json --contrast rfc6298 fixed`。

```json
{"end_ms":2500,"events":[[0,"send",1],[500,"send",2],[501,"send",3]],"routes":{"1":[[300,100]],"2":[[600,500],[7,9]],"3":[[5,5]]}}
```

独立推算 400 ms 首样本使标准 RTO 升至 1200，固定策略仍为 1000。第 3 段先抵达，需等第 2 段才能推进累计前缀。标准策略等到原发段 2 触发的 ACK3，于 1600 之前没有重传需求；固定策略在 1500 重发段 2，第 2 次尝试于 1507 作为重复副本到达，1516 触发累计 ACK3。实际输出首次差异为 (400,1200)/(400,1000)，共有重发前缀为 0；左支无重发见证，右支列出 (1500,2,2)、(1507,data,2)、(1516,ack,3)，后两行均标来源 (2,2)。用独立脚本断言时间、累计编号及来源均吻合。

**资料和产物。** 真实课堂案例运行 `python -B timer.py examples/ferry.json --contrast rfc6298 fixed --output /tmp/p15work/default-contrast.json`，用 cmp 与 evidence/contrast.json 比较通过。显式 ACK 脚本跑同一对照，route_provenance 为 false，两侧 observations 均为空。同刻排序、固定路径与采样策略的边界在 README 中可见；按已声明的简化发送端模型验收通过。未检验真实 TCP 栈、pcap 归因或大规模吞吐。[RFC 6298](https://www.rfc-editor.org/rfc/rfc6298.html)
