# 灯塔牌面的来源与复现

P09 的制作代理 Codex（本批次创作者标识 `/root/p09`）于 2026-12-03 为导入测试编写了两张原创牌面的生成程序。输入包括源码中的点坐标、色值、三角函数和固定文字，以及本机 DejaVu Sans 字体。灯塔正面由岸线、塔身、灯室及九条正弦波线组成。罗盘背面由同心圆、双色指针和轴心组成。源码里的几何图元可逐项检查。[原始生成脚本](generate.py)

初次运行脚本位于 `/tmp/p09-img-example.py`。归档副本与原文件的 SHA-256 均为 `83cca236a8de1014fac156f2a98618d7bdeefe38f75afa4b3909ee8fc824b4f2`。源图为 372 × 504 像素 RGB，JPEG 编码质量参数为 93。构图、配色与英文牌名来自本次程序创作，唯一外部图形资源为系统字体。脚本将字形栅格化。字体由 DejaVu 项目发布，基础字体版权归 Bitstream, Inc.，DejaVu 的更改属于公有领域。字体包所载的原始授权与署名见[字体许可](dejavu-license.txt)。

在项目目录运行 `python3 docs/art-source/verify.py`。核验程序会在临时目录重建两图，先逐字节比较存档，再检查 SHA-256。2026-12-03 本机实际运行结果如下。

| 存档 | 字节 | SHA-256 |
|---|---:|---|
| [needle.png](../../examples/art/needle.png) | 10,358 | `3091b89070676d18dd51de02e3aba893b34c5ab359336e2bdc542a2a7cbe33dc` |
| [return.jpg](../../examples/art/return.jpg) | 42,745 | `3230fe9cc5d287c1fc8dca9f66619d1b9e0c294cbbdb279281f1b00fa0bebc1b` |

本批运行环境使用 Pillow 13.0.0、FreeType 2.14.3、libjpeg-turbo 3.2.0、Pillow zlib 1.3.1、libraqm 0.11.0、HarfBuzz 14.5.0 和 FriBidi 1.0.16。Debian 字体包为 `fonts-dejavu-core 2.37-8`。其它栅格化或图像编码版本可能产生不同字节。

| 字体文件 | SHA-256 |
|---|---|
| DejaVuSans.ttf | `57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e` |
| DejaVuSans-Bold.ttf | `a4c5bc453ca281d90ea079e596da7ae0dfeb5777497c29ec254e76d97ff6f890` |
