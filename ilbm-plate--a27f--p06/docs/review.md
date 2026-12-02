# 独立复核：索引位平面、透明度与模式判定

审查人是批次独立审查员 `/root/method`，未参与本项目设计或实现。审查基准为 V1 提交 `98850344efa3e2058fd8d725807781fcbe4be3d1`，解码器 Git 对象为 `3bf73e357352a97eef96fe069b8b1c0d36348eff`。阅读了解码器、生成器、CLI 测试和说明。在 Linux、Python 3.12.14、FFmpeg 7.1.5 环境执行。三个 V1 单元测试组通过。

**真实输入。** 从 AmigaFFH 固定提交获取样本，核对 SHA-256 为 `24c1006cf046b9f777e866b7d0c35bbc3d7aa94931e87f85e35b23ee73ef13f8`。独立启动项目 CLI，读取 P6 头部后按每三个字节取得 RGB，按 P4 的行宽和高位优先规则提取不透明位。另以 FFmpeg 直接解码原始输入。比较覆盖透明位置下方的 RGB。尺寸为 320×200，三色平面、ByteRun1、透明索引模式，5085 个不透明像素，600 条来源记录。64,000 个 RGB 和 alpha 各自零差异。[固定样本](https://raw.githubusercontent.com/cran/AmigaFFH/19c650ad34617aea561b88d1203d8a35309743e0/inst/ilbm8lores.iff)

同法复核三个随附 ILBM。17×2 的独立遮罩和透明索引图分别有 17 和 25 个不透明像素。81×46 原创笔刷有 2565 个不透明像素。三文件的 3794 个 RGB 与 alpha 均相符。四文件共计 67794 个像素。本次独立比对运行 FFmpeg。

```sh
curl -fsSL https://raw.githubusercontent.com/cran/AmigaFFH/19c650ad34617aea561b88d1203d8a35309743e0/inst/ilbm8lores.iff -o /tmp/a27f-method-ilbm8lores.iff
sha256sum /tmp/a27f-method-ilbm8lores.iff
python -B -m unittest -v
python -B interop.py examples/*.ilbm /tmp/a27f-method-ilbm8lores.iff
```

**独立构造的边界。** 对 1024×1、一个颜色平面加遮罩、两项调色板的输入使用长度上限 128 的字面和重复包。颜色平面存为无操作字节 `80`、控制字 `7f`，随后是 `aa55` 重复 64 次。遮罩存为 `81 f0`。按项目头部布局，两个来源区间分别为 [88,218)、[218,220)，其解压后 SHA-256 均与手工原字节相同，PBM 含 128 个 `f0`，两种透明状态各有 512 个像素。额外检验了同一六平面索引输入在显式 CAMG=0 时能解码、缺少 CAMG 时被正确报告为歧义。

**发现一：特殊显示模式。** 向普通校准图加入单独的 `DYCP` 标记，V1 解码成功，清单仅记录其位置。AmigaOS 的块注册表将 `CTBL` 与 `DYCP` 同列为 Newtek Dynamic HAM 色彩块。若已识别该标记，静态单调色板解释应明确拒绝。该样本用于检查模糊或受损的输入，未将单独标记当作完整的 Dynamic HAM 有效样本。已要求负责人补上拒绝路径与 CLI 无残留输出测试。[AmigaOS 块注册表](https://wiki.amigaos.net/wiki/IFF_FORM_and_Chunk_Registry)

```python
from examples.make_samples import make, chunk
from plate import decode

data = make(bytes(24), extra=chunk(b"DYCP", b""))
print([c["id"] for c in decode(data)[2]["chunks"]])
```

**发现二：重复颜色与索引来源。** 以 2×1、一个平面、两项均为 RGB 12/34/56（十六进制）的调色板为例。两种 BODY 为 `40 00` 和 `80 00`，对应索引顺序 0,1 和 1,0。两次输出的 RGB、PBM、调色板频数完全相同，来源平面 SHA-256 有别。档案员需要源文件与位平面记录才能辨别具体像素的原索引。已要求负责人给出可重放的坐标追溯示例或等效证据。

初审结论：所列四样本的像素结果通过检验，已向负责人交付上述两项发现，等待对 V2/V3 复查签结。

最终独立复验 /root，aca56b845f9497d8da14cea39b9825ec130d4356。用两个码表颜色相同的 ILBM 经真实 CLI 各自导出，trace(0,0) 都得到 RGB [18,52,86]、opaque=True，原始索引分别为 0/1，CMAP 偏移分别为 48/51。对正常文件加入 DYCP 并修正 FORM 长度，CLI 返回 2，指出偏移 12 且未发布目标目录。8 项测试通过，包含逐包来源核对和篡改检出。原两项审查意见均已关闭，该项目独立审查通过。
