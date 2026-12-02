# Pixel Opbook · QOI 逐字节账本

第 68 号像素为什么花了 4 字节，而前一像素只花 1 字节？这件命令行工具可以把 QOI 文件中的任意字节、像素或缓存槽定位到具体指令。随附的 12 × 7 RGBA 图包含六种指令、跨行游程、颜色回绕、透明色和真实的缓存替换。既可读账本，也能用自己的图做无损编解码。

## 运行

需要 Python 3.10 或更新版本，主工具和单元测试仅依赖标准库。在本目录运行：

```sh
python3 opbook.py inspect examples/workshop.qoi --pixel 68
python3 opbook.py inspect examples/workshop.qoi --slot 28
python3 opbook.py inspect examples/workshop.qoi --byte 18
python3 opbook.py inspect examples/workshop.qoi --summary
python3 opbook.py inspect examples/workshop.qoi --jsonl > ledger.jsonl
python3 opbook.py encode examples/workshop.pam workshop-out.qoi
python3 opbook.py decode workshop-out.qoi workshop-out.pam
python3 -m unittest discover -s tests -v
```

本例中，像素 65 把 `173f61ff` 放入槽 28，像素 67 用 `INDEX 1c` 取回同一色值。像素 68 的 `573f61ff` 落在相同槽位，红色变化超出 DIFF 和 LUMA 范围，编码器用 `RGB fe573f61` 四字节写入并替换旧颜色。用 `--slot 28` 可看到后续哪次读取命中、哪次写入又把它换回去。[完整账本](evidence/workshop.txt) · [槽 28 的历史](evidence/slot-28.txt)

## 如何读结果

- `[start,end)` 包含起点、排除终点。字节偏移从文件第 0 字节计，像素序号为 `y × width + x`。一个 RUN 行可覆盖多行图像，它的整段像素共享同一个码字节。
- `--byte` 能定位多字节指令的任一操作数字节，也能指向宽、高、通道或末尾标记。`--pixel` 给出生成该像素的指令。`--slot` 追踪某一缓存槽参与的读和写。三种查询均保留全图汇总。
- 每行显示原始指令、前一像素、结果和写入槽。颜色用 RRGGBBAA；DIFF、LUMA 给出实际有符号 RGB 增量，通道按模 256 运算。INDEX 指向上次写入该槽的像素，初始零值单独标出。RUN 的最后一个像素成为该槽的最近来源。
- JSON Lines 的首条 `type=summary` 包含六类指令的字节数、块数、像素数。随后是 `chunk` 或被选中的 `framing`。未写入槽的 `prior_pixel` 为 null。只有先前已观察到的不同颜色被替换才计为 collision。文件总字节数始终等于 14 字节头、载荷与 8 字节标记之和。
- 检查在显示数据前验证整个文件。错误返回非零退出码，损坏的源文件不会替换已有目标。合法的输入可以原子替换指定的输出文件。

## 输入和边界

栅格交换用二进制 Netpbm PAM (`P7`)，每通道 8 位，`MAXVAL 255`、深度 3 或 4，`TUPLTYPE RGB` 或 `RGB_ALPHA`。支持普通头注释和 CRLF。这个子集的头限 4096 字节，图像上限 16,777,216 像素。若有 FFmpeg，可用 `ffmpeg -i picture.png -frames:v 1 -c:v pam -pix_fmt rgba picture.pam` 导入图片。

`encode --colorspace 0`（默认）表示 sRGB 色彩加线性 alpha；`1` 表示全通道线性。工具只记录标签，直接保留像素数值。普通 PAM 不保存 QOI 色彩空间标签，若要重建线性标签，应显式传 `--colorspace 1`。QOI 的通道提示不改变解码状态；即使头标 RGB，若实际流中出现非全不透明像素，导出也会保留 RGBA。

严格模式拒绝不合法的头、截断操作数、过长游程、未满或多余的像素载荷、同槽连续 INDEX、端标错误和尾随字节。图像输入与输出在内存中处理。检查时在线迭代指令，只有 64 个缓存槽；查询需要从头重建状态。这里的字节归属和互读结果不能直接推断编码速度或最优压缩率。

## 复现与对照

核心问题是首个 RUN 能否建立不透明黑的缓存，碰撞与 alpha 改变后两端是否仍逐像素一致。验收包括精确复原、每字节每像素对账、畸形输入被拒和独立解码。项目负责人为批次 3bac 的 P15。

```sh
python3 tools/make_examples.py
python3 -m unittest discover -s tests -v
python3 tools/crosscheck.py
python3 tools/risk_probe.py
```

`crosscheck.py` 需要命令 `cc` 和 C99 工具链，临时编译捆绑的上游 C 实现并双向互读。`risk_probe.py` 需要带 QOI 解码器的 FFmpeg。额外的官方图集验证需要 FFmpeg 和官方 ZIP 文件：

```sh
curl -fL https://qoiformat.org/qoi_test_images.zip -o qoi_test_images.zip
python3 tools/official_corpus.py qoi_test_images.zip
```

脚本先核对图集 SHA-256，然后对 8 张 QOI 与各自官方 PNG 解码后的 RGBA 字节逐一比较。[官方图集结果](evidence/official-corpus.txt) · [C 参考实现互读结果](evidence/crosscheck.txt) · [来源、对照和工作流依据](evidence/references.md) · [迭代记录](evidence/stages.md)

## 源码和许可

`qoi_codec.py` 实现全部六种编码与解码指令，`opbook.py` 提供 CLI、PAM 读写、账本与统计。示例由 `tools/make_examples.py` 生成。本项目的 Python、测试、原始栅格和文档采用 MIT 许可；`tests/reference/qoi.h` 是随独立互读测试使用的未修改上游源码。FFmpeg 通过外部进程调用。归档不含上游图片或 Pillow 源码。实际运行环境为 Linux、CPython 3.12.14、GCC 14 和 FFmpeg 7.1.5。[项目许可](LICENSE) · [上游许可](tests/reference/LICENSE)
