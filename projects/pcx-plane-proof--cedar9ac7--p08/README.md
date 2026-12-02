# PCX Plane Proof · 从像素查回原文件

数字档案转换后，如何解释一个像素为什么是红色？这个离线命令行工具把像素坐标还原为各平面的位、提供这些位的 RLE 游程，以及查色用的物理字节。也可以给出一个文件偏移，查看对应游程覆盖哪些可见像素，哪些部分只是行末填充。

![从 PCX 重新导出并复核的 Grace Hopper 肖像](evidence/hopper.png)

上图来自美国海军 Grace Hopper 官方肖像的 PCX 转码。可直接下载 [RGB PPM](evidence/hopper.ppm)、[真彩源文件](samples/hopper-rgb.pcx) 和 [索引色版本](samples/hopper-index.pcx)。

## 从一枚红点开始

在项目目录执行，主程序只用 Python 3.9+ 标准库，所有操作均可离线完成。

```sh
python pcxproof.py pixel samples/p_4_planes.pcx 0 0
python pcxproof.py locate samples/p_4_planes.pcx 25
python pcxproof.py info samples/odd_stride.pcx
python pcxproof.py palette samples/p_4_planes.pcx
python pcxproof.py export samples/hopper-rgb.pcx /tmp/pcx-proof-hopper.ppm
```

第一条命令在真实上游样本的字节 128、130、132、134 分别读到最高位 1、1、0、0。平面 0 提供索引最低位，合成索引 3。头部字节区间 [25, 28) 是 ff 00 00，像素呈红。第二条命令能核实 25 是色表第 3 项的 R 通道。所有物理地址从 0 起，区间右端均不包含在内。坐标从左上起，`file_xy` 加回源文件的窗口原点。[完整输出](evidence/v1-pixel.json)

```sh
python pcxproof.py locate evidence/cross-plane.pcx 0x81
python pcxproof.py locate samples/odd_stride.pcx 0x81
```

同一地址在两份文件中含义不同。第一份是专为检验物理边界编制的小文件。一段 c8 81 将八个 81 写入两个平面，每平面包含九个像素、七个未用低位和两个整字节填充。第二份是 371 × 150 的上游 PCX，ff ff 只覆盖第一行 x=0 至 62 的可见索引。[跨平面记录](evidence/v3-cross-plane.json) · [奇数步长记录](evidence/v3-odd-stride.json)

## 解码范围

- 接受 PCX 版本字段 2 和 5，支持 1 位的 1–4 个平面，以及版本 5 的 8 位单平面和 8 位 RGB 三平面。接受编码 1 的 RLE 及编码 0 的直接字节。两位 CGA、打包四位、老版本缺省 EGA 色表和多页 DCX 暂未实现。
- 2–4 个一位平面用 16 项头部 RGB 表。有物理色表时，`palette` 包含所有条目、原文件区间及该条目是否处在可编码的索引范围内。8 位索引图须有 0x0c 与完整 768 字节尾表。真彩 RGB 来自三个平面。单色按 Pillow 与 FFmpeg 的约定，0 黑、1 白，保留原索引并标明隐含色表，物理色表地址为 null。
- 按头部声明步长逐行展开。奇数步长标入摘要；跨行游程、0 次游程、截断和无法归属的尾字节以状态码 2 和物理偏移退出。像素或文件位置越界会给出具体坐标。栅格查询分别标出 RLE 计数和值字节，也支持单字节字面值。
- 首次打开时验证全图并保存每行的压缩起点。反查时二分定位行，再检查该行的游程。PPM 逐行导出，成功后原子替换目标。输入上限和展开平面总量各 64 MiB，最大像素数 24 × 1024²。PPM 保存解码后的 RGB 色值，原始索引、位序及色源保留在查询报告与源文件中。

## 实际复核

```sh
python -m unittest -v
python evidence/v0_probe.py
python tools/compare.py
```

第一条运行 11 组标准库测试。后两条需要 Pillow；完整对拍另外需要可执行的 ffmpeg 和 magick。对拍在临时目录真正导出并重新打开 PPM，比较所有 RGB 通道。五份输入共 142,135 像素，Pillow 13.0.0 与 FFmpeg 7.1.5 在全部 426,405 个通道字节上与本工具一致。ImageMagick 7.1.1-43 在四份输入上相同，在单色 pil184.pcx 的 193,104 个通道字节上全部相反。脚本独立验证此文件的指纹和逐字节黑白反转关系，报告原始差异数。[各文件摘要与差异数](evidence/against-decoders.json) · [测试输出](evidence/final-tests.txt)

|阶段|可复核的实际改变|
|---|---|
|V0|极小探针直接读四个物理位置和头表，与 Pillow 对照，得到索引 3 与红色。[探针](evidence/v0_probe.py) · [结果](evidence/v0.json)|
|V1|可从完整 PCX 导出 RGB，再取样查询位面、压缩段和色表。冻结脚本 SHA-256 为 4bd6caeb1b1a3d2708746e43f82532ef0d66f12068c435147767b6cdb557079e。[冻结版](evidence/versions/v1.py.gz)|
|V2|P07 用真实编码器生成 17 × 7 黑白图，检出 V1 错误将 59 个白点显示为黑色。改为显式单色约定后，独立生成的四种图像全像素相符。冻结脚本 SHA-256 为 1d1248859c58b70431c640759a01998c61749d35a99ee96542ff937b38b11466。[审查与复验](reviews/p07.md) · [冻结版](evidence/versions/v2.py.gz)|
|V3|V2 的 pixel 只能由已知坐标读出处。新增 locate，把原始字节直接反查到一行或多个平面中的像素范围、未使用位和填充。新增 palette，逐项导出色表来源。对五份文件执行像素→游程字节→像素区间的往返断言。[双向测试](test_pcxproof.py) · [色表示例](evidence/v3-palette.json)|

## 来源与使用条件

- P08 原创标准库解码、追溯、测试、跨平面边界样本与报告。需求依据、查阅的原始规范、实测参照和预先设定的验收条件见[研发约定](research.md)。
- p_4_planes.pcx、pil184.pcx、odd_stride.pcx 取自 Pillow 12.0.0 上游测试目录，按原样保存；源文件 SHA-256 在对拍结果内。随附 Pillow 的 MIT-CMU 许可文本。[上游目录](https://github.com/python-pillow/Pillow/tree/12.0.0/Tests/images) · [随附许可证](samples/Pillow-LICENSE.txt)
- 肖像系 1984 年美国海军官方照片 NH 96919-KN，美国联邦政府作品，在美国属公有领域。使用 Matplotlib 随包 grace_hopper.jpg 的副本，以 Pillow 缩至 97 × 114，再分别保存 RGB 和量化索引 PCX。量化会改变照片色值，各次无损核验均以对应 PCX 的 RGB 为准。可用 `python tools/make_portrait.py /path/to/grace_hopper.jpg` 从指定指纹版本重建。[美国海军馆藏](https://www.history.navy.mil/content/history/nhhc/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-96000/NH-96919-KN.html) · [版权说明](https://commons.wikimedia.org/wiki/File:Grace_Hopper.jpg)
- Pillow、FFmpeg、ImageMagick 作为独立工具在本机执行。核心程序不导入上述依赖；本目录附带五份示例和审查材料，不包含这三种程序的可执行文件。
