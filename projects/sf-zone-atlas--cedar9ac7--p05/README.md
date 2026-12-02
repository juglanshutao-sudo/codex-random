# SF Zone Atlas · 音色分区图

键号 72 在力度 69 时只触发 Air reed，力度升到 70 时 Buzz reed 加入，到 91 时只剩 Buzz reed。用这个命令行工具可以对自己的 SoundFont 预置做同样的检查。输出会指到具体 preset bag、instrument bag 和 sample header，便于回到音库编辑器调整错开的分区。

![原创示例预置的实际导出图](examples/coverage.svg)

## 直接体验

在项目目录使用 Python 3.11+，主工具只依赖标准库。在 Debian Linux、Python 3.12.14 实测。

```sh
python atlas.py examples/two-reeds.sf2
python atlas.py examples/two-reeds.sf2 --preset 0:0 --at 72:80 --key 72 --svg /tmp/reeds.svg > /tmp/reeds.json
python -m json.tool /tmp/reeds.json
python -m unittest -v
```

第一条列出音库的 bank、program 和预置名；第二条取零号预置。打开生成的 SVG 读整张图，打开 JSON 追查单个区域。将文件参数替换为自己的 SF2 路径即可。随附可重建的二层音色、[完整导出](examples/coverage.json)和[音库生成器](examples/build_bank.py)。

* `probe.paths` 给出指定键/力度下的所有有效路径，包含来源索引与样本名。bag 与样本索引从 0 开始。全局范围仅在局部同一生成器缺失时继承，然后求预置与乐器两层的交集。
* `coverage_exceptions` 将覆盖为零和多路径的所有格子压缩为互不相交的闭矩形。示例中两个样本的重叠范围为键 70–84、力度 70–90，共 315 格。全域 16,256 格中有 13,577 格静默、2,364 格单路径。叠层常是设计意图。
* `ladder.bands` 给出指定键在力度 1–127 的全部区段，`region_ids` 直接索引同一报告的 `regions`。相邻区间的样本即便数量相同，身份变化也会分开列出。力度 0 在 MIDI 中用于释放，不计入 note-on 覆盖。
* 输入缺少必要 hydra 表、索引越界、区间倒置及预置缺失均以状态码 2 退出。修正输入或使用清单中存在的预置再运行。生成图时请指定新的输出文件名。

工具以 SF2 静态触发映射为边界，忽略音量、衰减、调制器、独占类和后续包络。这些因素会影响实际听感。一个 region 表示一条触发路径，同一采样被两条路径引用会计为两条。音色和采样波形不写进报告。覆盖检查不能替代播放器、音质测量或完整 SF2 合规检查。

## 需求、参照与证据

Polyphone 用户明确希望在浏览音库时知道预置里有多少力度层，以及键盘能否同时按键和力度显示活动区域。本项目将这种检查变为可批量保存的二维覆盖表，目前没有用户访谈或节时测量。[需求 #234](https://github.com/davy7125/polyphone/issues/234) · [需求 #198](https://github.com/davy7125/polyphone/issues/198)

实际阅读了 FluidSynth 的全局继承与双层 range 交集，TinySoundFont 的离线分区展开和 note-on 匹配，以及 Polyphone 的范围图与样本选择。Atlas 保留完整路径与精确区间；这三个参照还提供音频渲染或交互编辑等更广能力。[FluidSynth](https://github.com/FluidSynth/fluidsynth/blob/master/src/sfloader/fluid_defsfont.c) · [TinySoundFont](https://github.com/schellingb/TinySoundFont/blob/main/tsf.h) · [Polyphone](https://github.com/davy7125/polyphone/blob/master/sources/editor/graphics/graphicsviewrange.cpp)

安装系统 FluidSynth 共享库后可运行以下可选对照。脚本每次演奏前清空并推进引擎，再读取引擎活动 voice 数，保存每组条件的原始结果。发行版自带音库仅用于测量，文件未随本作品分发。

```sh
python evidence/check_fluidsynth.py examples/two-reeds.sf2 > /tmp/reed-voices.json
python evidence/check_fluidsynth.py /usr/share/sounds/sf2/TimGM6mb.sf2 > /tmp/system-voices.json
```

在 Linux 上实测 FluidSynth 2.4.4，TimGM6mb 包 1.3-5；136 个真实预置各检查 8 个键/力度，1,088 次声部数逐项匹配。原创文件的 8 次检查也匹配。这是指定音库和探针上的实测。[真实音库原始结果](evidence/timgm-voices.json) · [原创音库原始结果](evidence/two-reeds-voices.json) · [测试日志](evidence/tests.txt)

开发工具为 Python、GitHub 源码与 issue、系统 libfluidsynth 和 GdkPixbuf SVG 渲染。主实现及示例文件是本项目原创，未导入参照实现或外部采样；外部项目保留各自许可。可选对照调用系统已安装的库。阶段、修正和独立复验见[研发记录](evidence/stages.md)及[独立评审](reviews/p02.md)。
