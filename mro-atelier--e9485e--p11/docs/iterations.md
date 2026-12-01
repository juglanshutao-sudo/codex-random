# 实现、独立意见与修订

| 阶段 | 输入与发现 | 改动及可复核结果 |
| --- | --- | --- |
| V0 | 直接建立菱形类，打印朴素遍历和调用 | 对比提前返回与不一致继承，保留原始 [输出](../evidence/v0/stdout.txt)。 |
| V1 | JSON 接收类的 MRO、协作分派及两版差异 | 通过 128 张图的真实 CPython 对照，下交独立评审。[原始验证](../evidence/v1/verification.txt) |
| V2 | P01 在冻结版本的 `diff` 重复指定 render，得到两条相同变更 | 先加入 render/footer/render 重复筛选测试，未修复时断言失败。按首次出现次序去重后，退出 1、变更项只有一次 render；不同方法顺序与原图验证正常。[审查](reviews/p01.md) · [复测](../evidence/v2/verification.txt) |
| V3 | 逐一指定接收类容易跳过间接后代，单看声明也无法知道改序后哪个组合类失效 | `impact` 取两版反向继承关系并逐一比较候选。只改 Layout，找出两种调用变化、一个仅 MRO 变化、一个无解组合。实际创建两版九个接收类，核对状态、顺序、执行链。另测更换方法行为被覆盖、类出现和消失。[实际报告](../evidence/v3/library-impact.json) · [验证输出](../evidence/v3/verification.txt) |

复验请从项目目录运行 `python verify.py`，再以 `python atelier.py diff examples/before.json examples/after.json Report --method render --method render --fail-on-change` 检查原问题，用 `python atelier.py impact examples/library-before.json examples/library-after.json` 查看间接影响。
