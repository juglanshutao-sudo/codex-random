# 朗诵拍谱 · Lantern Meter

把一首诗的音节标上轻重、留出换气，再跟点击声试读。谱上每一行都给出换行前的拍位、全曲时间和音节。适合反复比较同一句在不同节拍中的读法。Python 3.8+，只用标准库。

**先听《Night Ferry》**。前一句每拍一音。第二句的 “on the” 收在同一拍，5.000 秒和 5.3125 秒各响一次。第三句说完 “wait” 后，8.750 至 9.375 秒整拍留白。[样例录音](evidence/night-ferry.wav) · [对应排练谱](evidence/night-ferry.txt) · [可编辑原稿](examples/night-ferry.lm)

从此目录运行以下命令。默认把谱打印到终端，用 `--score` 单独保存文本，用 `--wav` 生成单声道 16 位 PCM 练习轨。

```sh
python3 lantern_meter.py examples/night-ferry.lm
python3 lantern_meter.py examples/night-ferry.lm --score my-score.txt --wav my-take.wav
python3 lantern_meter.py examples/night-ferry.lm --bpm 72 --wav slower.wav
python3 lantern_meter.py examples/rain-listener.lm --wav rain.wav
```

## 自己排一行

把下面的内容保存为 UTF-8 文件，或将它通过标准输入传给 `python3 lantern_meter.py -`。以 `#` 开头的行是注释。

```text
@title 渡口两读
@bpm 84
@meter SwS
-船 +来。
@meter w.S
-船 | +来。
```

第一行留空首拍，让轻读的“船”落在第二拍，重读的“来”落在第三拍。第二行在首拍读“船”，把相同长度的空白改成句中呼吸。编辑时用空格分开音节，以 `+` 表示重读、`-` 表示轻读，`|` 独占一拍。标点直接附在音节后面。重读点击响度更大、音高更高。

每个 `S`、`w` 或 `.` 占一拍，分别表示重拍、轻拍、整拍休止。`@meter`、`@bpm` 从下一诗行起生效。默认 96 BPM、八拍 `wSwSwSwS`；每行独立从模板首拍开始。`--meter` 和 `--bpm` 对整首覆盖；改变速度会保留同一排法。模板可写 1 至 256 拍，速度 24 至 300 BPM。每个发声拍最多装两个音节；排不进去时，错误会定位到原稿行。

[《檐下听雨》](examples/rain-listener.lm) 前两行的尾拍留白，第三行六拍连读，末行减至 60 BPM 并把换气移到第二拍。[逐拍谱](evidence/rain-listener.txt)

## 排法怎样选

动态规划保留音节顺序，计算每一拍排一个音节、等分两个或留空的总代价。与槽位力度不符加 6，两音共拍加 3，后半拍重读再加 6。空置强拍加 3、弱拍加 2、休止不加。明确的换气放在休止、弱拍、强拍分别加 0、1、3。代价相同时从左到右先试单音，再试双音，最后留空。模板休止只接受空白或换气。作用域是单一诗行，复杂度为拍数乘音节数。谱中 `/` 分开前后半拍，括号提示保留的重音偏差。每个 WAV 边界从全曲有理数时间单独换算为最近采样帧。

当前每拍等长，双音各半拍，由作者切分音节和选择重音。每个明确换气和模板空槽在 WAV 里都留白；谱面说明各自用途。点击用于伴读，原稿可另行持有或录制人声。

## 验证

```sh
python3 evidence/probe.py
python3 -B -m unittest -v
python3 evidence/listen_check.py
```

V0 穷举两种手算对照；第一种从顺次填入的 15 分降到留首拍的 3 分。V1 对齐、停顿、半拍、错误回滚和变速跨行样本测试通过；示例 WAV 回读与 ffprobe 的原始结果一起保存。[V0 原始输出](evidence/v0.txt) · [V1 用例](test_meter.py) · [测试记录](evidence/v1-tests.txt) · [WAV 实测](evidence/v1-audio.txt) · [方法参照及验收](RESEARCH.md)

## 选段起拍

排练《檐下听雨》最后两句时可从第三诗行开始。先跟三下预备拍，再按原稿的 76 BPM 读第三行，在末行切换为 60 BPM。完整稿的行号与选段的实际播放时间都会保留在谱上。

```sh
python3 lantern_meter.py examples/rain-listener.lm --lines 3-4 --count-in 3 --score closing.txt --wav closing.wav
python3 lantern_meter.py examples/night-ferry.lm --lines 2 --count-in 4 --bpm 72 --wav second-line.wav
```

`--lines` 按有音节或换气的诗行从 1 编号。单行写 `2`，包含两端的区间写 `2-4`。整篇先做格式检查，选段继承前文生效的模板、速度和全局覆盖。预备拍可取 0 至 32，默认 0；使用选段首行的实际速度，第一下重、其后弱。若选段以换气开头，预备拍结束后仍留足整拍空白。源文件和标准输入都接受 UTF-8 文件开头的单个 BOM。

V2 修正了独立审查发现的带 BOM 文稿首行误报。普通和带 BOM 的文件及 stdin 共四种输入，生成的谱与 WAV 逐字节相同。V3 增加选段和预备拍；上例实际回读 13 个拍位，含五个重音、七个轻音和一拍完整静音，共 177684 帧。另测选段首拍换气、双音分拍、两种非整除 BPM、越界保护，默认示例谱和 WAV 经 cmp 与 V1 保存版本逐字节相同。[V2 测试](evidence/v2-tests.txt) · [V3 测试](evidence/v3-tests.txt) · [选段逐帧结果](evidence/v3-excerpt.txt) · [复现脚本](evidence/excerpt_check.py)
