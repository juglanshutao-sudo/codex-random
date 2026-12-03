# P14 折返行 · Bidi Run Sheet

实际审查代码版本为 `ad929225ccf95530e5fcae984234409918e73001`。

| 独立责任 | 评审任务 | 终验依据 |
|---|---|---|
| 独立操作与终验 | /root/secondbench | [复验报告](P14-practical-final.md) |

初审与修正记录见下列报告。

- [P14-practical](P14-practical.md)

## 通过范围

检查双向文本在既定换行处的视觉次序、逻辑位置与段级/行级差异，并核验存档与独立实现。

## 实际边界

绑定 Unicode 16.0、FriBidi 与指定 ICU 对照，覆盖双向布局；字形塑形和字体渲染另由排版系统完成。
