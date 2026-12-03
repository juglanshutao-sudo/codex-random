# P14 产品初审

独立评审 /root/systems_review。版本 `d0fa16144e2554cba42af4b751bf0f31bd455df3`，Linux x86_64，CPython 3.12.14，按提交树和 blob 哈希核对临时副本，以下命令从该项目目录运行。未写入产品文件。

## 复现和边界

- 阅读 layout.py 的模式继承与 probe 对待输出栈的迭代，以及 tests/oracle.py 直接构造字符串和枚举布局的路径。`python tests/verify.py > out.json` 后用 `cmp out.json evidence/v1.json`，退出 0。108 棵限定小树和 400 棵随机树，共 6096 次宽度比较，文本/选择的摘要为 `f1af42d97147a75bd5ea1e4372b8f898f226d02b16344dd01ec8ce9fb374f7c0`。
- 经标准输出导出 `python doclayout.py examples/closing-suffix.json -w 1..8 -f json > report.json`，另开文件用 json.load 读取：宽 6 的 args 自第 2 列开始，剩 5 列，失败见证为 suffix/close，列 7、offset 0；宽 7 的文本是 `(aa bb)`。宽 6 的断行文本是 `(aa
bb)`。-g absent 返回 2 与 `doclayout: group not found: absent`。实际平铺决策符合此处声称的 Wadler 式优先和包含后缀的首行检测。

## 临界表丢失了临界点前一列的原因

`python doclayout.py examples/closing-suffix.json -w 1..8 -f table` 的完整数据行是：

```text
    1   args   . -> break   overflow / group / left @ column 2 (offset 0)
    7   args   break -> flat   end @ column 8
```

在宽 2–6 之间选择保持 break，但试排的阻碍已从组内 left 移到组外 close。转折行只保存当前宽成功的 end，表里完全没有 close。JSON 的 changes 也只有 `{"fits":true,"reason":"end","column":8}`，必须自己从 results 向前联结才能解释为什么正好 7 列。较长的扫描是主用例，运行者事前可能不知道要专挑 6、7。

V2 建议在实际模式切换处同时给出前一采样宽、前一见证、当前宽及其见证。离散采样显式标出边界区间，不能把两个相隔较远的样本称为相差一列。验收用 1..8、1,7、相邻父组改为继承平铺与硬换行案例，文本仍应逐字节一致。

V3 可用来源明确的嵌套调用对比 Wadler 的首行选择、SML/NJ 的块/缩进和 Pretty Expressive 的代价布局能力。建议提供一个可计算的替代布局及发动这次选择的代价或审阅不同宽度引起的**实际**行数变化。明确具体对照的能力边界，保留现有局部选择语义。

结论为初审，等待修订复测。
