# 阶段记录

## V0 · 验证别名传播

2026-12-02。目标是检验同一字符码在两处显示时，重新定义字模会影响哪些位置。建立仅含两个槽、两个显示单元的模型，分别原地替换和将一个单元迁至另一槽。

```sh
python prototype/alias_probe.py
```

输出保存在 [evidence/v0-alias.json](evidence/v0-alias.json)。原地覆写意外改变另一格，迁移后只有目标格发生变化。这个实验还不能说明满八槽转换是否可行，也未测量设备扫描和闪烁。

## V1 · 满槽动画与逐指令重放

2026-12-02。实现批量帧解析、容量预检、位图去重、下一次使用索引、撤回旧引用与按格增量写入；增加独立解释器、终端码位与预览、GIF 导出及两个原创输入样例。

两个取舍影响编译结果。其一，八槽已满时可以直接覆写或先清空原来的显示单元。选择后者，保证每条载入指令都没有活跃旧引用，代价是瞬时空白和额外写入。其二，选择基于未来帧的淘汰需要完整输入；这适用于离线动画，实时逐帧生成超出本次范围。

```sh
python glyph.py compile examples/ferry.json -o examples/ferry.ops.json
python glyph.py verify examples/ferry.json examples/ferry.ops.json
python glyph.py replay examples/ferry.ops.json --frame 6 --gif examples/ferry.gif
python validate.py
```

验收运行记录见 [evidence/v1-validation.txt](evidence/v1-validation.txt)。正例 12 帧、384 格、3980 ms 完全一致。同名异位和异名同点阵均被别名保护覆盖。反例在第 2 帧列全九种字模与坐标，已存在的输出文件保持原值。故意篡改两条 LOAD 后，即使最后逐帧点阵恢复，核对也定位了两个受误改的显示单元。固定随机种子另重放 1536 帧、36864 格，全部与直接展开的输入一致。检查了原始 GIF 的首帧、第 7 帧和末帧图像，文件可解码为 12 帧 500×120，灯、太阳与月牙出现在预期位置。

本项目采用文件和 CLI 工作流。终端显示槽码和按帧点阵，动图展示整段效果；不需要窗口环境。实机总线时序和转换中短暂空白的持续时间仍待测量。V1 已准备交独立评审。
