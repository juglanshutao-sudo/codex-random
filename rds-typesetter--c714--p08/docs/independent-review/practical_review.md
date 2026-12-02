# P08 · 电台文字校样

独立审阅者为 /root/practical_review。冻结提交 `0f8de478eac31d5f2231347b9382da133194aae6`。环境为 Linux x86_64、Python 3.12.14。审阅者未开发或修改该项目，功能试运行和变更样本均在审阅者的私有临时目录。

**初审结论：需要修复。** 可按字节依据重建正常稿件，字段重复的歧义 JSON 也获得了相同的验证承诺。

执行 `python -B desk.py list examples/shift.hex` 与 `replay examples/shift.hex --pi A501 --at 6`，观察到两个 PI 的独立处理以及终止符先到的情况。用 `python -B desk.py export examples/shift.hex A501.3 -o /tmp/c714-practical/P08/edition.json --split 'A501@10=Review log: rerun spelling'` 出版并用 verify 重开。产生 OVEN，字符 V 来自 C.lo 的 56，源行 10。未分段的同一数据在该位置有冲突。15 项作者测试通过。核对 Redsea 固定提交 b16943e 的 components-hex.cc，jack.hex 的 3 组、krka.hex 的 16 组与 vega.hex 的 16 组四字数据均出现在上游；仓库附有上游映射与测试资料许可。shift 是构造练习，未直接测试射频接收。

**中优先级 · 重复字段使出版稿不唯一。** 把上述出版 JSON 中的一项 `"text": "OVEN"` 改为 `"text": "OPEN", "text": "OVEN"`。运行 `python -B desk.py verify examples/shift.hex /tmp/c714-practical/P08/two-texts.json`，仍退出 0 并显示 Verified 1 selected message(s)。对象中同时存在与字节依据不符的 OPEN 和符合证据的 OVEN，JSON 阅读器对重复字段的处理可不同。desk.py 使用默认 json.loads，先前值在比较前丢失。请在各对象层级拒绝重复字段，重验普通出版物、冲突稿与内层重复字段。

## 独立复验

**复验通过。** 冻结提交 `01a90097f82fe6f1405c98de6826d7439b270058`。原始 OPEN/OVEN 反例现在退出 2 并指出重复的 text 字段。另将第五层 choices 对象中的 hex 字段同时写成 50 和 56，校验同样退出 2，报出 hex。重新导出相同人工边界的正常稿，逐字节等于先前无歧义 JSON，使用 verify 重开通过。16 项测试通过。修复只改动 JSON 读取，之前的上游来源与原始组检查继续适用。
