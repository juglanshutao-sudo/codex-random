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

若已安装 Pillow，下面的命令会从独立指令流渲染单次播放的动图。

```sh
python glyph.py replay ferry.ops.json --frame 1 --gif ferry.gif
python validate.py
```

## 输入

最小场景可以直接保存为 JSON。

```json
{"width":2,"height":1,"glyphs":{"水滴":[4,4,14,14,31,31,14,0]},"frames":[{"ms":300,"cells":[["水滴",null]]},{"ms":400,"cells":[[null,"水滴"]]}]}
```

- 单控制器可用 1 或 2 行、每行最多 40 格，亦支持四行、每行最多 20 格。四行共用同一组八个字模。每行明确填满所有格子。模型覆盖单控制器可见窗口。
- 每种点阵由八个 0–31 整数组成，从上到下排列，位 4 是最左点。单元引用区分大小写的字模名。重复 JSON 字段报错。
- `null` 和八行零点阵均显示 ROM 空格，不占用可编程槽。不同名字的相同点阵共享一个槽。
- `ms` 为写完这一帧后的停留毫秒数，范围 1–65535。GIF 时间以 10 ms 为单位取整，JSON 保留原值。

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
| [Arduino LiquidCrystal API](https://github.com/arduino-libraries/LiquidCrystal/blob/master/docs/api.md) | createChar、setCursor、按字节 write 的驱动对应关系 | JSON 指令可映射到驱动，尚未实机接线验证 |
| [Adafruit CircuitPython CharLCD API](https://docs.circuitpython.org/projects/charlcd/en/stable/api.html) | create_char 的槽位和八行行数据直接符合输入格式 | 预览用软件解释器，无板卡通信、I²C 时序或背光管理 |

MIT 许可证覆盖源码、说明、原创数据与渲染结果。权利文本见 [LICENSE](LICENSE)。阶段记录和验证命令见 [STAGES.md](STAGES.md)。
