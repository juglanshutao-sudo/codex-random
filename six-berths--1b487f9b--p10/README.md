# 六码头换班 · Six Berths

一首 60 秒的原创钢舌鼓三乐章。六片钢中，同一次敲击可以长鸣，也可以被另一只手截短。第三章把空拍留给渐次落下的闸门。

[听作品母带](album/six-berths.wav) · [听相同敲击的无压音对照](album/open-tongues.wav) · [双手动作谱，三页 A4](album/score.pdf) · [109 个定时事件](album/events.csv)

在项目目录运行以下命令，在浏览器打开终端显示的地址。试听不需联网或安装第三方库。点乐章可跳到起点；播放中切换录音会接在原位。音图按音舌排列，楔形示意余响、竖线表示触压。印谱每小节上下双行，一个格等于 0.4 秒。数字对应 D3、A3、C4、E4、G4、D5 六个固定音。

```sh
python3 listen.py
```

| 乐章 | 时段 | 听谱入口 |
|---|---|---|
| I　开港 | 0–19.2 秒 | 低 D 上方递来短句。15.2 秒左手触 ① 时，⑤ 的高声仍穿过空拍。 |
| II　换班 | 19.2–38.4 秒 | 前两遍形成值班节律。第 11 小节（32 秒）右手接走左手的低 D，随后左手反过来压住右手的高 D。 |
| III　落闸 | 38.4–60 秒 | 回声的间距拉长。56.4 秒左手收住最后的低音，随后松开，让安静留在录音里。 |

## 谱与声音

需求是给听众一首能带走的作品，给打击乐演奏者一份可核对的接触谱。4/4，四分音符＝75，共 18 小节。适合个人跟谱和课堂比较制音。可先只拍两行重音，再把「压／持／释」接回去。

`music/score.txt` 是写定的原创谱。每行八格，每手占一行。数字敲击编号音舌，`>` 为重、`~` 为轻、`x` 为按、`o` 为松、点号为空格。音高无需因手别改变。力度、击点时刻、声场和母带增益在两轨严格共用。每音五个近谐模态；接触只增加本舌损耗。松手从残存能量接续；共享的轻微鼓壳声与短反射在触压之后也可继续。数字模型及演奏法是合成示范，尚无实体乐器或演奏者验证。动作谱的音舌索引不规定鼓面布局。

## 复现

Python 3、NumPy 和 SciPy 用于制作及验收，PDF 由 Chromium 打印。运行命令将 WAV、事件 CSV、图形数据和可印 HTML 生成到 album/。在浏览器打开 album/score.html，按 A4、原尺寸、无页眉页脚另存 PDF。可给渲染器传 `--out 目录` 留住原版。两轨立体声 PCM16、32 kHz、1,920,000 帧，尾部共用 160 毫秒余弦淡出。

```sh
python3 evidence/probe.py
python3 render.py
python3 check.py
```

关键困难是让跨拍共鸣保持连续，并让交班在双手上成立。检查三章指定频带、邻音、第一处触压前逐样本相等、峰值、尾静音、错释放与占手冲突。数值阈值和四种呈现方案在 [制作手记](evidence/studies.md)，成品实测见 [音频核验](evidence/qa-v1.txt) 和 [播放器操作](evidence/browser-v1.txt)。本环境可验证有声解码、播放时钟和频带差异，主观辨章仍待真人试听。

## 参照与距离

下列三篇资料由批内声音研究者查阅。音乐、动作谱、音色实现和图形均为本项目原创。

- RAV Vast 描述手指触及已振动的音舌。作品将触压写成独立动作，缺少真实鼓面、指腹压力和触点位置的测量。[RAV Vast · Damping](https://ravvast.eu/en/blogs/news/main-terms-in-the-world-of-steel-tongue-drum)
- Yamaha 展示在颤音琴上以另一手消去上一个音。本谱把分工写到同拍双行，未验证不同掌幅或棒法的可达性。[Yamaha · Vibraphone Teaching Tips](https://hub.yamaha.com/music-educators/instruments/perc/vibraphone-pedagogy/)
- HAPI 区分鼓身共鸣与每片音舌的尾声。这里仅合成一个低电平壳体模态，未校准实体耦合和房间脉冲响应。[HAPI · What Is a HAPI Drum?](https://hapidrum.co/steel-tongue-drum-what-is-a-hapi-drum.aspx)

## 回听一次触压

点选乐章后按「回到触压前」。三个定位分别是 14.4、32.0、39.6 秒，停在相应触压前 0.8 秒。播放、切到另一版、再次按定位钮，即可核对同一动作。播放器交互回归可运行 `python3 tests/player.py`，需 Playwright 与 Chromium。
