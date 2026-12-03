# 第九个字模

为 HD44780 兼容字符液晶编译 5×8 图标动画。把图标画成八行整数，为每一帧排好字符格，编译器会给出字模槽载入、屏幕单元写入和停留时间。单帧第九种独立点阵会触发带坐标的诊断。整段动画可以使用超过八种图案。

![用指令流重放的十二帧轮渡](examples/ferry.gif)

轮渡在两盏共用字模的航标灯之间航行。返程时熄灯，空出的槽先装太阳，随后装月牙。十二帧共十种非空点阵，每帧恰用八种。示例及点阵均为本项目原创。

## 运行

在项目目录运行，使用 Python 3.10 或更高版本。编译、核对及终端预览只需标准库。

```sh
python glyph.py compile examples/ferry.json -o ferry.ops.json
python glyph.py replay ferry.ops.json --frame 7
python glyph.py verify examples/ferry.json ferry.ops.json
python glyph.py compile examples/overflow.json -o over.ops.json
```

最后一条命令预期以状态 2 退出，并指出第 2 帧的九种图案、别名和所有出现位置。修复方式是合用一种图案、移除一个图案或把该状态拆成两帧。编译失败时保留已有输出。省略 `--frame` 可依次打印全部帧；终端预览使用 Unicode 盲文点阵。

若已安装 Pillow，下面的命令会从独立指令流渲染单次播放的动图并执行包括 GIF 回归在内的完整检查。

```sh
python glyph.py replay ferry.ops.json --frame 1 --gif ferry.gif
python validate.py
```

## 放进 Arduino 工程

[HarborPanel.ino](examples/HarborPanel/HarborPanel.ino) 是一个可从 Arduino IDE 打开的完整示例，配套的 [Harbor.h](examples/HarborPanel/Harbor.h) 已由 [20×4 港区信号场景](examples/harbor20x4.json) 生成。每行两端显示同一信号，转向时同时换灯。整块屏幕共用八个槽。

```sh
python glyph.py compile examples/harbor20x4.json -o harbor.ops.json
python glyph.py arduino harbor.ops.json --name harbor -o examples/HarborPanel/Harbor.h
python validate_arduino.py
```

将头文件放在草图旁，包含它后调用 `glyph_harbor::play(lcd)` 即可单次播放。函数内部的 `lcd.begin(20,4)` 初始化并清空当前屏幕，恢复光标、闪烁和显示平移的默认状态。每个 WAIT 都是阻塞的 `delay`。在 `setup()` 中调用会停在末帧，在 `loop()` 中调用会逐次清屏重播。修改 `--name` 可以在同一草图引用多段不同动画。导出前会重放输入的指令流；有活跃引用的槽覆写会触发带指令位置的错误。

示例选用 Uno、四位并行接口和官方 LiquidCrystal 1.0.7。RS 接 12、E 接 11、D4–D7 依次接 5、4、3、2，R/W 接地。电源与对比度按模块规格连接。接线可在草图构造函数中修改。先安装 Arduino AVR Boards 1.8.6 和 LiquidCrystal 1.0.7 后，可在项目根执行目标板编译。

```sh
arduino-cli compile --fqbn arduino:avr:uno examples/HarborPanel
```

使用 Arduino CLI 1.2.2 实际构建该示例得到 3896 字节程序、117 字节全局变量。更长动画会生成更多调用，最终大小以具体草图的构建报告为准。尚未接板运行。

单控制器 20×4 的四行 DDRAM 地址依次为 `0x00–0x13`、`0x40–0x53`、`0x14–0x27`、`0x54–0x67`。跨行写入会逐格重新设定光标。该驱动以显示宽度决定第三、四行偏移，因此 16×4 的行首是 `0x00, 0x40, 0x10, 0x50`。支持范围是这种标准布线的单控制器；40×4 双控制器屏幕需要独立片选及两套字模内存。[LiquidCrystal 1.0.7 初始化与寻址实现](https://github.com/arduino-libraries/LiquidCrystal/blob/1.0.7/src/LiquidCrystal.cpp)

本地宿主验证需要 g++。提供官方 1.0.7 的 `src` 目录后可复验真实驱动产生的 GPIO 脉冲。校验程序比对两个固定源码摘要，两次编译、运行随附草图，从使能引脚的下降沿复原每个命令字节、数据字节和驻留边界，并检查全部可见单元以及 CGRAM 每行写入当时的旧引用。[总线轨迹](evidence/panel-bus.txt)

```sh
python validate_arduino.py --liquidcrystal-src /path/to/LiquidCrystal/src --trace panel-bus.txt
```

## 输入

最小场景可以直接保存为 JSON。

```json
{"width":2,"height":1,"glyphs":{"水滴":[4,4,14,14,31,31,14,0]},"frames":[{"ms":300,"cells":[["水滴",null]]},{"ms":400,"cells":[[null,"水滴"]]}]}
```

- 单控制器可用 1 或 2 行、每行最多 40 格，亦支持四行、每行最多 20 格。四行共用同一组八个字模。每行明确填满所有格子。模型覆盖单控制器可见窗口。
- 每种点阵由八个 0–31 整数组成，从上到下排列，位 4 是最左点。单元引用区分大小写的字模名。重复 JSON 字段报错。
- `null` 和八行零点阵均显示 ROM 空格，不占用可编程槽。不同名字的相同点阵共享一个槽。
- `ms` 为写完这一帧后的停留毫秒数，范围 1–65535。GIF 以累计时长量化到 10 ms，每个源帧至少占 10 ms，所以次百分秒的密集快帧会延长。JSON 和 Arduino 延时保留原值。

## 调度与重放

编译器根据完整动画预先索引每种点阵的使用帧。进入新帧时锁住它需要的常驻点阵，优先选择空槽，随后淘汰下次使用最远的候选。同距离优先淘汰屏上引用较少的候选，再按槽号稳定打破平局。淘汰前将指向它的旧单元写成空格，载入新点阵后只修改码位发生变化的单元。保护旧引用会产生短暂空白，实际器件、总线和驱动的刷新耗时影响可见效果。

输出 JSON 的 `ops` 按顺序执行。程序假设开始时可见屏幕已清空、光标和闪烁关闭、没有显示平移，每次重新执行都应恢复此初态。槽中的旧内容可以任意。动作表以 Arduino LiquidCrystal 为例。

| 指令数组 | 控制器动作 |
|---|---|
| `["LOAD",s,[…8行…]]` | `lcd.createChar(s, rows)` 写 CGRAM，s 取 0–7 |
| `["CELL",r,c,b]` | `lcd.setCursor(c,r)` 切回 DDRAM 并定位，然后 `lcd.write((uint8_t)b)`。r、c 从 0 起，b 是槽号或空格字节 32 |
| `["WAIT",ms]` | `delay(ms)`，在此边界采集屏幕实像 |

`machine.py` 只读这些指令，分别保存八份点阵和各单元字节。每次 WAIT 读出当时的 CGRAM 还原图像。即使一次错误覆写在下一帧之前已恢复，解释器也会登记操作号和受影响单元。操作号和指令诊断中的坐标均从 0 起。输入容量错误使用从 1 起的帧号、行、列。

输出中的 `stats` 是编译统计，独立重放忽略它。轮渡样例执行 10 次 LOAD，逐帧重载当前全部独立字模的基线是 96 次，另有 86 次按帧、按独立点阵计的驻留命中。63 次 CELL 中有 3 次用于先撤回旧引用。以上计数衡量指令数量，未测量实物延迟。

## 需求、参照与范围

资料观察于 2026-12-02。直接需求来自一位字符液晶贪吃蛇作者，其屏幕上几处蛇身同时引用同一个图案槽，改写时多处画面跟着变化。作者原帖使用 20×4。这里以原创 16×2 轮渡为重现场景，工作流是画图、编译、定位第一个超容画面、修改排布、重放核对。目标设备是常见 5×8 单控制器；采用离线整段编译和支持短暂写入空格均为本项目假设。[Arduino Forum 原帖](https://forum.arduino.cc/t/more-than-8-custom-characters-with-a-20x4-lcd/953247)

| 实际查阅的参照 | 纳入的行为 | 边界与差距 |
|---|---|---|
| [Hitachi HD44780U，页 13、19](https://www.pololu.com/file/0J72/HD44780.pdf) | 内存分离与八槽硬上限 | 模型仅呈现可见窗口和指令边界，不模拟字符扫描、忙标志、镜像码位或 5×10 模式 |
| [Arduino LiquidCrystal API](https://github.com/arduino-libraries/LiquidCrystal/blob/master/docs/api.md) | createChar、setCursor、按字节 write 的驱动对应关系 | 生成可编译的播放头文件，已核对官方驱动 GPIO 轨迹，尚未实机接线验证 |
| [Adafruit CircuitPython CharLCD API](https://docs.circuitpython.org/projects/charlcd/en/stable/api.html) | create_char 的槽位和八行行数据直接符合输入格式 | 预览用软件解释器，无板卡通信、I²C 时序或背光管理 |

MIT 许可证覆盖源码、说明、原创数据与渲染结果。权利文本见 [LICENSE](LICENSE)。阶段记录和验证命令见 [STAGES.md](STAGES.md)。
