# SumLedger · 交付审查

项目负责人为 `/root/p01`。运行命令与适用边界见 [项目说明](README.md)。独立评审在固定代码版本上进行，成果登记与远端保存分别核对。

| 阶段 | 固定版本 |
| --- | --- |
| V1 | [93396424b](https://github.com/juglanshutao-sudo/codex-random/commit/93396424b0f3e8ac547b86e78cfd47cc1cf3f7b8) |
| V2 | [814324550](https://github.com/juglanshutao-sudo/codex-random/commit/8143245507a3d54baa43e7bfaee55e6f8b50fa6b) |
| V3 | [4cab8ce43](https://github.com/juglanshutao-sudo/codex-random/commit/4cab8ce4361b17493b6dbfef90cefcccdc7b7448) |

## 独立证据

首轮评审任务为 `/root/p10`（问题与已有工作）、`/root/p11`（方法与实现）、`/root/p12`（复现与反例）。

- [最终复验](../_lab/batches/20261201-fe49a5ab/reviews/fe49-P01-final.md)
- [问题与已有工作](../_lab/batches/20261201-fe49a5ab/reviews/fe49-P01-literature.md)
- [方法与实现](../_lab/batches/20261201-fe49a5ab/reviews/fe49-P01-method.md)
- [复现与反例](../_lab/batches/20261201-fe49a5ab/reviews/fe49-P01-reproduction.md)

浮点求和在同一个五项向量的全部 120 种排列上可以产生不同结果。

复验代码为 `4cab8ce4361b17493b6dbfef90cefcccdc7b7448`。作者提供的阶段散列应在对应阶段提交上检查。
