# 旧图逐点校样 · HAM Lantern

Amiga HAM6 图像的一个像素可以继承左侧颜色，再改写一个分量。选中画面中的一点，工具会说明红、绿、蓝各在哪里最后一次写入，并给出对应平面行的文件位置。下图为项目原创的 193×104 像素样本。[输入 ILBM](examples/harbor.iff)

![原创港口图像](examples/harbor.png)

## 查看、追溯与导出

程序使用 Python 标准库。本批在 Python 3.12.14 验证，交叉解码使用 FFmpeg 7.1.5。

```sh
python ham_lantern.py inspect examples/harbor.iff
python ham_lantern.py trace examples/harbor.iff 82 40
python ham_lantern.py export examples/harbor.iff harbor-export.png
python -B -m unittest discover -s tests -v
python evidence/compare.py
```

每一行从调色板首项重新开始。原始平面和 ByteRun1 压缩平面均按 16 像素填齐；图像支持无掩码或单独的掩码平面。默认保留文件内的调色板，也可选择 `--palette ocs` 查看 4 位通道假设的影响。像素追溯仍会校验后续行，损坏数据会被定位。支持范围为带显式 CAMG 的静态六平面 HAM ILBM。[微图原始输出](evidence/probe.txt) · [像素见证示例](evidence/trace.json)

## 如何核验

预研以两张 4×2 手算图检验红、绿、蓝改写及换行复位。完整流程在原创港口图上独立解码源 IFF 与导出 PNG，比对全部 60,216 个 RGB 字节。随后使用 Aminet 的历史 A4000T HAM6 文件，对照全部 491,520 个 RGB 字节。第三方原图可由原站取得，仓库保存输入摘要、像素摘要与尺寸。下载后解开 LHA，再将其中的 IFF 文件路径交给 `python evidence/compare.py 文件路径`。[历史样本](https://aminet.net/package/pix/illu/A4000T_HAM6) · [样本摘要](evidence/historical.json) · [逐文件比对](evidence/comparison.txt)

## 使用依据与参照

软盘数字化者 MercuryVapour 在 2022-03-13 记录了从 Amiga 磁盘映像提取 ILBM/HAM、尝试打开并查看图像的过程。本工具针对迁移时“色差从哪一个压缩包或像素开始”的问题增加可追溯读数。[实际工作记录](https://www.mercuryvapour.co.uk/2022/03/13/opening-files-from-amiga-disks-on-the-pc/)

| 查阅的参照 | 在本项目中核对的内容 |
|---|---|
| [AmigaOS ILBM 规范及附录 C](https://wiki.amigaos.net/wiki/ILBM_IFF_Interleaved_Bitmap) | 平面次序、按行填充、ByteRun1 边界及 HAM 控制位。 |
| [FFmpeg IFF 解码器](https://ffmpeg.org/doxygen/4.4/libavcodec_2iff_8c_source.html) | 源码中的扫描行初始颜色，以及实际可执行解码器的全图 RGB 输出。 |
| [Netpbm ilbmtoppm](https://netpbm.sourceforge.net/doc/ilbmtoppm.html) | 现有位图和掩码导出流程，以及要求明确显示模式的实用边界。 |

附带的微图、港口素材和生成器由本项目创作。历史样本的哈希对比只覆盖这一份馆藏输入。硬件显示色彩、动画、HAM8 及动态调色板属于本版范围之外。

本目录未另行授权再分发原创程序及随附原创素材。外部文献和历史资料沿用各自的许可。

[独立审查、修订及可复现的验收记录](reviews/README.md)
