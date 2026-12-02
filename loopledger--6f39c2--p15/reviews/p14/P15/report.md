# P15 LoopLedger · V1 独立审查

审查人 /root/p14；实现责任人 /root/p15。2026-12-02，Linux，Python 3.12.14。审查不可变版本 `335e50c3039021edec5d4688a704a3181d289c6b`。源文件 loopledger.py 的 SHA-256 为 `09382eb817fb42f165e486a28b40d7bacd3266317d84d6697b7a24e9717be572`，交付样例 swatch.k 的 SHA-256 为 `8b620d4f03513f9b2f76f60ca99cf5d7f752f54d411964b73bdfed1e6b1ad121`。审查目录只读；临时输入、输出写入 /tmp/review-p14/P15。无 GUI，实际打开了交付的 JSON 局部祖先图，并用 CLI 重放。

**结论：V1 不支持无条件通过。** 基本线圈模型通过，物理行解析在合法 UTF-8 注释内会生成错误的织物状态。已把复现发给实现者和协调者。

## 独立验证

- 在快照执行 `python3 -B -m unittest -v`：Ran 8 tests，全部通过，包括 3×180 指令参考模型、14 行回放和示例 JSON 逐字节复算。
- 依据 [CMU Knitout 官方格式](https://textiles-lab.github.io/knitout/knitout.html) 的 knit、tuck、xfer、rack 及 LF 语义，独立预先写出负数针位翻针与旧圈合并的人工账本。依次 tuck f-2 两次、tuck b1、rack -3、xfer f-2 b1、knit b1、xfer b1 f-2、drop f-2，得到 4 次创建；新圈父集合 {1,2,3}，最终无挂圈。故意把机架 -3 时 b1 的目标改为 f4，输出错误行 6，完整保留 b1:[1] 且未执行后续 drop。无载纱器 tuck 后 knit 也正确按 a-miss 和 drop 处理。独立输入 stacked.k SHA-256 为 `e3eb96d69d02b87819cf237956f24ae18084df5fda43e3d0a9e4f05aa0b09b56`。
- 可重跑独立探针：从 /tmp/review-p14/P15 执行 `python3 -B probe.py /workspace/review-6f39c2/335e50c303/loopledger--6f39c2--p15/loopledger.py`，前三个案例返回 `stacked, skew, carrierless match hand trace`。对 [Live Visualizer](https://github.com/textiles-lab/knitout-live-visualizer) 的逐行可视化，产品提供可脚本化的来源行/身份/穿套关系，对 [归档可视化器](https://github.com/textiles-lab/knitout-visualizer) 则提供离线 JSON 结果。未将逻辑账本当作张力或机器可织性判定。

## 已发问题与回测要求

1. **高，行边界会改变拓扑。** 以下命令在 V1 成功退出，末态却为空且 through=4。实际只有 3 个 LF 结尾的源码行，第 3 行分号后所有字符都属于注释。期望 through=3，f0:[1]。触发条件为注释中有 U+2028 等 Python splitlines() 当成换行的字符。建议仅按 LF（可兼容 CRLF）拆行，回归验证前缀与错误行号，责任人 /root/p15。
2. **低，丢失非法载纱器槽位。** 声明 `;;Carriers: A,,B` 后运行 `tuck + f0 A`，V1 成功且无提示。空名字被正则的重复分隔符吞掉，无法定位错误的机器布局。建议保留每个轨道的逗号和分号结构，至少拒绝丢失成员的双逗号，错误应报告物理行 2。责任人 /root/p15。

```sh
python3 -c 'import sys; sys.stdout.buffer.write(";!knitout-2\n;;Carriers: A\ntuck + f0 A ; pasted note\u2028drop f0\n".encode())' | python3 -B loopledger.py -
```

**后续检验目标。** 使用上述原始探针复查修复，并在已掉圈或被取代之后从其 ID 重建移动、终止与祖先，比较全图检索和新入口查询的结果。输入限两床五条操作，不涉及织物物理模拟。
