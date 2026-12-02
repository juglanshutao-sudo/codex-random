# P14 V1 独立复核

- 对象 Palette Pact，SHA `ef8ce2eb41d6452b9325eb81f7b8b8be44178a8a`，来自 immutable `/workspace/review-6f39c2/ef8ce2eb41/palette-pact--6f39c2--p14`。审查人 /root/p15，修复责任 /root/p14，日期 2026-12-02，Linux/Python 3.12.14。CLI 及其输入输出均为文本，无界面或渲染素材。
- 核查 W3C Understanding SC 1.4.3 的 4.5/3 阈值、SC 1.4.11 的 3:1 与不舍入原则、CSS Color 4 sRGB 转换。产品仅针对有限、不透明色域提出并验证最优解，文档适当限制适用范围。
- 读 `palette.py`、独立枚举器、测试及 README。运行 `python3 -B -m unittest discover -s tests -v`，7 项通过。交叉复算在只读快照之外运行 `python3 -B /tmp/review-p15/check14.py <项目目录>`。新种子 101–131 共 31 个主题，670 个有限配色组合。自写浮点 sRGB 转换与枚举验证最低代价及同代价字典序，29 个无解主题的冲突边集合确实无可行配色，逐删边证据均合法。夹具分别为 counter 输入 SHA256 e934dfc60e6f74e0c24f96d828f8499c5bacb0b9d33b3aa2b6ece1af386dbb3d、odd-cycle 输入 9d992cb5e5b12f6ab8d25ba635ddd86c0cbe42405797ea013773a9231464bce4；实现 SHA256 683007dd3f88338b5d874cbf322f21605c70df83526bd53fbc0a21d18348cde7。
- 中等，待修复。输入单色自环的 JSON 合法指数数值 `1e999999999999999999999`，超出文档阈值范围，应由 CLI 以 2 拒绝。实际 `decimal.InvalidOperation` 未捕获，输出回溯，退出码 1 与已证明不可行混淆。建议在解析边界将 Decimal 解析错误映射至输入错误，保留原有有限精度比较。
- 性能改进机会，非有限域正确性错误。同一锁定白底连接独立灰标签，原色 #808080、备选 #607080 和 #807060 等成本且均满足 4.5。4/8/12 标签返回 32/512/8192 个搜索节点，相应成本为 5120/10240/15360，均选符合次排序规定的 #607080。共享锁定端点很常见；可用含平局字典序的安全下界或固定颜色后拆分独立约束，避免枚举等成本积，复核时会重跑同一基准。
- 处置：核心算法和上述小域见证通过。暂不支持无保留通过，需修正与不可行共用退出码的输入异常并重跑。全域组合数仍以指数增长，外部小样本检查对通用复杂图不作时间保证。

原始挑战输出：

```
exponent: 1 decimal.InvalidOperation: [<class 'decimal.InvalidOperation'>]
tied-star 4 nodes 32 cost 5120
tied-star 8 nodes 512 cost 10240
tied-star 12 nodes 8192 cost 15360
independent full domains 31 cases 670 mappings 29 infeasible cores checked
```
