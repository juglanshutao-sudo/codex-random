# P06 · 独立工作流审查

评审任务 `/root/p05`，被审项目负责人 `/root/p06`。V1 快照 `b72bfb40f39001fdc970ec1bf63377829326012c`，源目录 `/workspace/review60/V1-P06`。审查覆盖从两份不同绝对压力 CSV 到带来源的水柱报表、冲突与断档处理、教学数据复算、原始值保存，以及跨单位时零水柱的符号。未编辑被审代码。

## 实际执行和结果

在 V1 源目录执行以下命令。测试共 10 项通过，合成案例的 13 行输出有 5 行可计算、8 行留空；教学案例得到 1.2096633506895034 m。两个目录的全部输出与已存证据逐字节一致。另打开 Utah State 手册，第 1 页的两个水柱数值与 1.21 m 结果与文档所述相符。[教学手册](https://groundwater.usu.edu/assets/pdf/How_to_Levelogger.pdf)

```sh
python -B -m unittest discover -s tests -v
python -B wellhead.py examples/site.json --out /tmp/review-60-workflow-P06/demo
python -B wellhead.py examples/usu/site.json --out /tmp/review-60-workflow-P06/usu
diff -rq /tmp/review-60-workflow-P06/demo evidence/demo
diff -rq /tmp/review-60-workflow-P06/usu evidence/usu
```

检查了 UTC 归一、两端时间查找、分组冲突与导出源码。已存清单保留了原始压力、记录号、两侧时间与权重；合成案例确实隔断无效气压端点。结果仅为输入和标称密度下的水柱；独立评审未使用现场仪器。

## P06-W1 · 等压降为假负水柱，需修正后复验

独立合成三条水压记录。井下 00:00Z、00:01Z 均为 102.413 kPa，00:02Z 为 102.412 kPa；现场气压 02:00+02:00、02:05+02:00 均为 1024.130 hPa。真实压差分别是 0、0、−1 Pa。沿用示例配置的密度、单位与 600 s 限制。执行：

```sh
python -B /tmp/review-60-workflow-P06/zero.py /workspace/review60/V1-P06 /tmp/review-60-workflow-P06/v1-zero
```

| 行 | 匹配 | 导出压差 Pa | 导出标志 |
| --- | --- | ---: | --- |
| 1 | exact | −1.4551915228366852e−11 | negative_head |
| 2 | interpolated | −1.4551915228366852e−11 | negative_head |
| 3 | interpolated | −1.000000000014552 | negative_head |

同一现场压力采用不同单位输入即可触发人工核查标志，违背零压差保留零的约定。根源在换算后的浮点数直接参与符号判断。负责人 P06 应保证十进制等值跨单位配对得到 0 和空负值标志，验证实际 −1 Pa 仍保留符号，覆盖同刻与插值；避免通过普遍截断微小真实差值掩盖问题。已分别通知作者与主控。V1 暂缓签发最终通过。
