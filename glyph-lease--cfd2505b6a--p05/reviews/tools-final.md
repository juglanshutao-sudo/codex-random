# 第九个字模 · V3 独立终验

任务 P05，批次 20261202-cfd2505b6a。冻结提交 dd867f71ffc3af3e94a671e3a5136d9ae755ddec。评审者 review_tools，未参与实现。先看已交付的总线序列、成品草图与示例，再从此提交逐 blob 还原到临时目录。环境为 Linux x86_64、Python 3.12.14、Pillow 13、g++ 14.2、Arduino CLI 1.2.2、AVR Boards 1.8.6 和 LiquidCrystal 1.0.7。

## 长停留与旧功能

重用 V1 报告的 still.json（1×1 空格，11 帧，各停留 65535 ms）。运行 `python glyph.py compile still.json -o still.ops` 和 `python glyph.py replay still.ops --frame 1 --gif still.gif`，均退出 0。以 Pillow 的 ImageSequence.Iterator 分帧读回，各帧分别为交替的 65540、65530 ms，末帧 65540 ms，总和 720890 ms，与原始总长 720885 ms 的量化差 5 ms。两端皆为同一空白画面。V1 故障关闭。另跑 `python validate.py`，十二帧轮渡、九图案报错、可见覆写错误和 128 个随机场景通过。

## 驱动与新增四行布局

```sh
python validate_arduino.py --liquidcrystal-src /tmp/cfd-p05-driver --trace reviewbus.txt
cmp reviewbus.txt evidence/panel-bus.txt
/tmp/cfd-p05-arduino/arduino-cli compile --config-file /tmp/cfd-p05-arduino/config.yaml --build-path /tmp/review-tools-final3/P05/avr --fqbn arduino:avr:uno examples/HarborPanel
```

驱动源码内容摘要通过校验。脏内存起播和原地重播，两次均产生 273 个总线/等待事件，40 个不同的 DDRAM 写地址，240 个可见格状态与 JSON 全部一致。交叉编译到 Uno 给出 3896 字节程序内存、117 字节全局变量。

另建 16×4 场景：只有第 3 行第 1 格及第 4 行第 16 格引用相同点阵（八行取 17），一帧 123 ms。执行下列命令，用生成的 Harbor.h 替换临时副本里的头文件。

```sh
python glyph.py compile corners.json -o corners.ops
python glyph.py arduino corners.ops --name harbor -o Harbor.h
cp examples/HarborPanel/HarborPanel.ino corners.ino
g++ -std=c++11 -I /tmp/cfd-p05-driver -I host -x c++ corners.ino host/runner.cpp /tmp/cfd-p05-driver/LiquidCrystal.cpp -o corners
./corners
```

独立从 RS 与相邻两次 E 下降沿拼出最后四个总线字节 `C 90 / D 00 / C DF / D 00`，随后 `T 123`。四行共享同一个槽，第三、第四行分别落在 DDRAM 0x10、0x5f。V3 在软件编译、GIF、官方驱动 GPIO 及 Uno 目标构建范围内通过。接线、光学刷新及器件时序没有经过实物测量。
