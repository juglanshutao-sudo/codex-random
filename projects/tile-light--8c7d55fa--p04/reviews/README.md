# 一格光量 · 独立评审

项目负责人 `/root/p04`。评审使用冻结版本的源码与样本，执行范围和发现见原报告。

| 职责 | 实际评审任务 | 被审提交 | 报告 |
|---|---|---|---|
| 问题与文献 | `/root/research_question` | [651835e6](https://github.com/juglanshutao-sudo/codex-random/commit/651835e631111b36228ecdf9d647b9a7a0a34d45) | [记录](question.md) |
| 方法与实现 | `/root/research_method` | [651835e6](https://github.com/juglanshutao-sudo/codex-random/commit/651835e631111b36228ecdf9d647b9a7a0a34d45) | [记录](method.md) |
| 独立复现与反例 | `/root/research_reproduce` | [651835e6](https://github.com/juglanshutao-sudo/codex-random/commit/651835e631111b36228ecdf9d647b9a7a0a34d45) | [记录](reproduction.md) |

## 问题闭环

第三评审构造了重建结果完全丢失细白线、但块边接缝误差仍为零的案例。报告展示了这一指标的盲区，并分别核对辐射亮度与逐像素色差的相反排序。

## 可复现证据

- [evidence/conditions.csv](../evidence/conditions.csv)
- [evidence/tile-light.png](../evidence/tile-light.png)
