# 逐格曝光单

在 CSV 里安排哪一层要换画、停住或消失，离线拍成可循环播放的透明 APNG。适合已经在绘图软件中备好分层 PNG 的短镜头作者。

**先看成片**　[《潮间信号》动画](evidence/tide-signal.png) · [四页打印校样](evidence/tide-signal-proof.pdf) · [原始摄影表](demo/sheet.csv) · [动作设计与参照](docs/design.md)

![潮间信号，灯塔在傍晚的港湾扫过起伏的小船](evidence/tide-signal.png)

## 拍一次镜头

实测 Python 3.12.14 和 Pillow 13.0.0。已有 Pillow 的环境可以直接运行。其他环境可用 `python -m pip install -r requirements.txt` 安装依赖。

```sh
python shoot.py check demo
python shoot.py render demo take-01
```

在浏览器内打开 `take-01/preview.png` 循环播放。对照 `take-01/ledger.csv` 与 `take-01/frames/00005.png` 单格审画。账目给出每格真实占用的画号、起止时间（单位秒，左闭右开）、拍摄备注和合成后原始 RGBA 的 SHA-256。重复曝光仍会生成一个可单独索引的帧，适合导入其他剪辑工具。

### 按摄影表审片

打开 `take-01/proof.html`，每行同时显示帧号、起始时码、实际合成画面和逐层画号。画稿的墨迹缩图保留透明度，棋盘格显示底色。明写同一个画号会再次标作换画；保持格标出继承结果，包括清空后的透明。原尺寸合成位置以左侧画面为准。

用浏览器的打印功能选择 A4 横向或另存为 PDF。每份取八格、最多四个层列；更多层按底至顶分到后续页，每份均重印合成帧和备注。阅读或搬运 HTML 时保留同一输出目录内的 `frames` 和 `proof-cels`。可选的 `shot.json` 字段 `title` 决定校样标题。超长备注可使浏览器增加纸页。

## 改一处停顿

1. 复制整个 `demo` 为 `my-shot`，用文本或表格编辑器打开 `my-shot/sheet.csv`。选用 UTF-8 CSV 格式保存。
2. 把第 5 格的 `light` 从 `lamp1` 改为 `-`，第 6 格保留 `.`。保存并关闭。再次运行 `python shoot.py render my-shot take-02`。
3. 对照两个账目。灯从第 7 格亮起，第 5、6 格发生变化，其他各格保持原来的画面。要让画号本身发生变化，可以替换 `cels` 中的对应 PNG，再拍一遍。

|填写|该层的结果|
|---|---|
|画号，例如 `boat3`|取工程内 `cels/boat3.png`。第一格可以直接起画。|
|`.`|保持上一格的结果，包括上一格的透明状态。|
|`-`|清空该层。第一格无画也填这个符号。|

第一列 `frame` 从 1 连续编号，末列 `note` 可空。中间按 `shot.json` 的 `layers` 排序，从底向上按 source-over 合成。空白动作格会报错，避免误认成保持。每行占一格，`fps` 为 1–120 的整数。新建镜头时复制 `shot.json` 并修改 `size` 与层名，准备同尺寸静态 PNG，以图稿的文件主名填表。所有路径相对镜头文件夹。输出目录需用新名称，便于保留前一版样片。单镜头支持 1–4096 像素边长；内存用量随独立画稿数和画幅增长。色彩采用输入的 8 位 RGBA 数值，建议先用绘图软件统一为 sRGB。这里只处理固定摄影机和整张对位的画稿；原画、声音和剪接在相应工具中完成。

## 演示与证据

《潮间信号》含港湾底景、五张灯光、八张帆船、三张浪花，32 格，12 fps，总计 8/3 秒。帆船每四格换画，灯与波纹独立使用保持和透明格。[美术源文件](demo/make_art.py) 用原创形状、配色和固定种子的纹理产生对位图稿及原始表。重新生成请在工程副本中运行，此脚本会写回该副本的演示摄影表。

```sh
python checks/probe.py
python checks/replay.py
python checks/quotes.py
python checks/proofs.py
```

[V0 编码探查](evidence/v0.txt) · [V1 复制、重拍、透明、错误路径与逐帧校验](evidence/v1.txt) · [V2 错误定位](evidence/v2.txt) · [V3 摄影校样核对](evidence/v3.txt) · [轮次与已知边界](docs/rounds.md)

代码、原创画稿及演示摄影表依 [MIT](LICENSE) 发布。Pillow 使用 HPND 许可证，验证时使用系统 FFmpeg 解码，运行渲染器仅需 Pillow。参照资料均为设计依据，没有复制第三方图稿。

## 独立验收

复验源码为 `1c1fabad6039`，项目树为 `14e6615161f9`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P15/)。
