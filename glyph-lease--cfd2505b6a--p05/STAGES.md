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

## V2 · 长停留及原需求屏幕

根据独立复验的 11 帧长停留反例，批次负责人作为实现助手将 GIF 编码改为逐个完整图像块写入同一个全局调色表。每帧各自持有不超过格式上限的延迟，避免编码器合并同图后超出范围。重新打开 GIF 实测 11 个画面，共 720890 ms，源时长合计 720885 ms，差 5 ms 来自 GIF 的百分之一秒单位。新增单控制器 20×4 四行共享字模检验。原有 1,536 帧和超容量用例仍通过。见 evidence/v2-validation.txt。尚需将编译结果接到真实 LiquidCrystal API。

## V3 · 从四行显示窗口到驱动总线

2026-12-03。从已冻结的 V2 继续，查阅 LiquidCrystal 1.0.7 的 `begin`、`setCursor` 和 `createChar` 实现。新增 `glyph.py arduino`，从完整、已重放的指令流生成普通 C++ 播放函数。包含头文件即可集成，分别用作用域内八字节行数组、无符号字节和毫秒延时调用驱动。导出器拒绝瞬时的活跃槽覆写，失败时保留原有文件。原创 HarborPanel 展示跨四行、八处信号灯共用字模时的安全交换。

```sh
python validate.py
python validate_arduino.py
python validate_arduino.py --liquidcrystal-src /path/to/LiquidCrystal/src --trace panel-bus.txt
arduino-cli compile --fqbn arduino:avr:uno examples/HarborPanel
```

宿主桩及真实库均由 GCC 14.2.0 从包含生成头文件的同一份 .ino 编译、链接并运行。真实库路径通过 SHA-256 校验其版本。读取四根数据线与 RS、E，复原四位握手后的总线字节。第一遍从全部 DDRAM 为槽 0、CGRAM 每行全亮的脏内存开始；第二遍沿用末帧内存。每遍 273 个事件，逐字节、逐次停留匹配 JSON；3 帧共 240 格、1320 ms，四行最左与最右地址均实写。逐个 CGRAM 行写入时检查了全部 80 个单元。四行第九种图案诊断定位到第 4 行第 20 列。长停留后切换成亮帧的负例另检查 GIF 末帧像素及 230 ms 延时，并按现行编码器重新生成内置轮渡动图。

另用 Arduino CLI 1.2.2、Arduino AVR Boards 1.8.6、LiquidCrystal 1.0.7 构建了真正的 ATmega328P 可执行文件。编译器报告示例闪存 3896 / 32256 字节、全局 SRAM 117 / 2048 字节。构建产物留在临时目录，项目提供可重建的完整草图。

总线文件中 C、D 的数值为十六进制命令和数据，T 为十进制毫秒。[作者复验记录](evidence/v3-validation.txt) · [273 项总线轨迹](evidence/panel-bus.txt)。逻辑测试覆盖标准单控制器；总线轨迹来自宿主，电源、电气时序和实屏观感仍需实物验证。
