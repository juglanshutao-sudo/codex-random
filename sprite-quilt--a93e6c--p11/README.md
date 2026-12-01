# Sprite Quilt · 灯蛾图集

把一叠可编辑的像素帧编成一张游戏纹理，交给别人后，还能把每一帧放回原画布上的位置并恢复时间。输入是普通 PNG 和可手改的 JSON。输出有一张透明图集、一份帧映射，以及一段可以直接在浏览器播放的 APNG。

![灯蛾原速循环预览](example/compiled/preview.png)

示例“灯蛾”由 8 帧组成，有连续的两次停留、翅形平移和一次熄灯。总时长 858 ms。相同翅形各存一次，得到 3 个图块和一张 71 × 26 的纹理。未裁剪的 8 格横排需 12,288 个像素，本例图集需 1,846 个，面积减少 84.98%。映射文件另占 2,033 字节。面积与传输字节是两个指标。

## 运行

Python 3.10+，Pillow 10–13。实测 Linux、Python 3.12.14、Pillow 13.0.0。以下命令在本目录执行。每次导出写入一个新目录，便于随时比较版本。

```bash
python -m pip install -r requirements.txt
python quilt.py build example/moth/quilt.json build-01
python quilt.py check build-01 --source example/moth/quilt.json
python quilt.py restore build-01 edit-02
```

打开 `edit-02/f0003.png`，用像素编辑器修改翅尖。打开 `edit-02/quilt.json`，把第三帧的 `ms` 从 67 改成 110。可以在 `frames` 数组中调整条目顺序，也可复制一项增加停留。文件名是相对于工程 JSON 的路径。每张 PNG 必须与 `canvas` 一样大。

```bash
python quilt.py build edit-02/quilt.json build-02
python quilt.py check build-02 --source edit-02/quilt.json
```

用自己的素材时，按播放顺序明确列出文件。默认每帧 100 ms，随后可在工程里单独调整。程序将源文件复制为独立的可编辑 PNG。

```bash
python quilt.py new walk walk-left.png walk-middle.png walk-right.png --ms 80
python quilt.py build walk/quilt.json walk-atlas --max-side 512
```

## 游戏侧读取

`atlas.json` 的 `frames` 按播放顺序排列。每帧含 `name`、`ms`、`tile` 和 `offset`。按 `tile` 的零基索引查 `tiles`，提取 `atlas.png` 中相应的 `[x,y,width,height]`。在原始 `canvas` 上，从左上角向右、向下量取 `offset` 粘贴。每帧先清空画布；遇到 `tile: null` 显示透明画布并等待该帧时长。例如灯蛾第 3 和第 5 帧都用图块 1，分别放在 (11,5) 和 (21,3)，停留 67 和 112 ms。

每个图块留一像素透明外边，纹理适合最近邻过滤。编译器按高度排序，用多个候选货架宽度比较最终外接面积。输出限一页，`--max-side` 默认 2048，最大 4096；含间隔无法放入时会报错。启发式装箱不保证最小面积。详情见[文件约定](docs/format.md)。

`atlas.json` 和 `atlas.png` 两个文件足以恢复工程；`preview.png` 可以单独播放。部分代码托管站将 APNG 转成静态缩略图，在支持 APNG 的浏览器中直接打开原文件即可播放。每次恢复会写出新的逐帧 PNG 和工程 JSON。恢复保证解码后的 8-bit RGBA 字节、尺寸、名字、顺序和时长，原文件名及其他 PNG 附加信息不属于恢复范围。

## 复验

```bash
python evidence/v0_probe.py
python tests/acceptance.py
```

第一条复现相邻相同帧在 Pillow 常规 APNG 导出中合并的现象。第二条在临时目录运行导入、编译、删去源工程访问路径、恢复、改像素、改时长、重新编译与损坏检测。它独立解析 APNG 块序号和分数秒，用手算偏移与 RGBA 反例核对结果。若本机有 FFprobe，还会对照另一个解码器报告的八个时间戳。环境差异可能改变 PNG 压缩字节，本测试在下列固定证据环境下亦核对样例可逐字节重现。

- [立项、公开使用需求与三个参照](docs/charter.md)
- [V0 小试结果](evidence/v0.json)
- [V1 实测结果](evidence/acceptance-v1.json)
- [可直接编辑的灯蛾工程](example/moth/quilt.json)及[原始绘制脚本](example/make_moth.py)

灯蛾示例图像及其绘制脚本为本项目原创，按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。独立评审由批次维护方记录。

## 供线性纹理过滤使用的图集

`python3 quilt.py build example/moth/quilt.json filtered --extrude` 会把每个图块边缘的 RGBA 颜色延伸到已有的一像素间隔中，包括四角。渲染器在图块边界做双线性采样时，透明间隔可能使边缘变暗。对照中的不透明角点与空白各取一半，默认图集得到 127.5 的平均 alpha，延边后为 255。图集尺寸、帧坐标、恢复后的像素和 APNG 时间线一致。此模式针对基础纹理层；使用 mipmap 的应用还需按缩小级数设计更宽的间隔。

`python3 tests/render_edges.py` 会导入创作者图像、用两种模式编译并独立逐像素核对，也检查旧版误拒的 1001 ms 帧。[新验收](evidence/v3-edges.txt) · [修订与评审](docs/iterations.md)
