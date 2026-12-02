# Umbrella Type · 伞下字

让一行字随伞骨撑开、停住、再收起。动画师在 JSON 里写字幕、拍数和伞骨比例，可直接定位一帧检查，或渲染循环 GIF、接触表和可叠到其他画面上的透明字幕序列。

![Pocket weather 的 WRITES 定格](evidence/frame-052/proof.png)

[播放 Pocket weather](evidence/pocket-weather/loop.gif) · [看逐段接触表](evidence/pocket-weather/contact.png) · [播放中文作品《夜折》](evidence/night-fold/loop.gif) · [看夜折接触表](evidence/night-fold/contact.png)

## 从改一个词开始

需要 Python 3.10+、Pillow 10+ 和可用的 TrueType 或 OpenType 字体。实际运行环境为 Python 3.12 与 Pillow 13。示例中英文使用系统字体；Linux 的 Debian 软件包为 `fonts-urw-base35`、`fonts-dejavu-core`、`fonts-noto-cjk`。也可用 `--font /path/to/font.ttf` 指定同时覆盖作品标题与字幕的字体。小字时间标签使用 DejaVu Sans Mono。安装依赖后无需联网。

```bash
python -m pip install -r requirements.txt
cp scores/pocket-weather.json my-score.json
# 用文本编辑器将第一段 RAIN 改成 POUR。输出目录使用一个新名字。
python render.py my-score.json my-render
python render.py my-score.json my-frame-17 --proof-frame 17
python render.py my-score.json my-production --all-frames --type-layer --width 960
```

- `loop.gif` 为循环动画。打开 `contact.png` 可看静态版；每行依次显示闭合、部分显字、全开驻留、部分消隐和复位。帧号从零开始。
- `frames.json` 记录每帧的开始、时长、字幕、机械阶段、滑套行程比例和半跨。GIF 按百分之一秒计时，清单给出编码后的毫秒数。
- `--proof-frame N` 只渲染指定帧，输出带画面的 `proof.png` 和可供合成的透明 `type.png`。
- `--all-frames` 附带逐帧校样，每页至多 24 帧。`--type-layer` 附带每一帧的真 RGBA 字幕，命名为 `type/0000.png` 等；在合成软件中按谱面 FPS 导入图像序列。可选宽度为 384、576、768、960，宽高比恒定为 3:2。
- 更换输出目录即可保留不同版本。解析、字体或渲染失败会给出错误，成功渲染后才出现目标目录。

## 写节奏与伞骨

对照 [英文谱](scores/pocket-weather.json) 和 [中文谱](scores/night-fold.json)。每段至少给出 `text`。例如：

```json
{
  "title": "晴雨之间",
  "bpm": 90,
  "fps": 16,
  "palette": "night",
  "rig": {"stretcher": 1.18, "outer": 1.05, "gear": 0.72},
  "cues": [
    {"text": "雨过", "beats": [1, 2, 1], "peak": 0.8, "reveal": "right"},
    {"text": "天青", "beats": [1.5, 2, 1], "reveal": "center"}
  ]
}
```

| 参数 | 范围与作用 |
| --- | --- |
| `bpm`、`fps` | 每分钟 30–240 拍，每秒 6–30 整帧。累计拍点取最近帧，避免多段累积舍入误差。 |
| `beats` | 三个数按展开、驻留、收拢排列，每值 0.1–16 拍。两段运动各至少两帧，驻留至少一帧。太快时请提高 FPS 或延长拍数。 |
| `peak` | 0.35–1，滑套最大行程比例。短行程也可显完该段文字。 |
| `reveal` | `left`、`right` 或 `center`，根据每个字符在整行中的位置确定显隐先后。 |
| `rig` | 双侧内杆均为 1。撑杆 `stretcher` 1.02–1.5，外杆 `outer` 0.6–1.5，角传动比 `gear` 0.45–0.9。 |
| `palette` | `poppy` 纸色朱红，`night` 夜蓝淡墨。 |
| 文字与长度 | 1–12 段，每段至多 24 个可打印的预组字符，标题至多 30 个。按左到右的独立字形排版，适合中英文短句。每谱最多 480 帧。 |

滑套沿伞轴运动。每侧肘点是以内杆和撑杆长度作半径的两圆交点，外杆由固定角传动比随动。两端的实际跨距决定字位、字号过渡和显隐。纸伞伞面的弧边和织点是绘图层，模型描述理想平面机构，不计算伞布的风载与弹性。详见[机械与设计取舍](docs/design.md)。

## 核查

```bash
python -B check_rig.py
python -B -m unittest -v test_umbrella
python -B verify_samples.py
```

[测试记录](evidence/v3.txt) · [独立评审、修正与复验](docs/review.md) · [创作工作流、三个参照与字体许可](docs/sources.md)

负责人为本批 P15。源文件分别为 `mechanism.py`（约束和节拍）、`artwork.py`（图层与排版）和 `render.py`（命令、导出与校样）。项目编号为 20261201-88bbedb1-P15。
