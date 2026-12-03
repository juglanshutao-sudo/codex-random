# 数据出处

Claudiane Fukuchi、Reginaldo Fukuchi、Marcos Duarte，《A public data set of overground and treadmill walking kinematics and kinetics of healthy individuals》，Figshare，第 6 版，DOI [10.6084/m9.figshare.5722711.v6](https://doi.org/10.6084/m9.figshare.5722711.v6)，许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。2026-12-02 从[元数据](https://api.figshare.com/v2/articles/5722711)核对文件、作者及许可，从[模型](https://ndownloader.figshare.com/files/11341412)核对骨盆 TRACKING_NAMES。

源文件 WBDSc3d.zip，Figshare 文件 68193898。成员 WBDSc3d/WBDS01walkO01C.c3d 原始 SHA256 为 9349ee4a3a8f3abb8f7af721add206e34d5d4c7051ca57aeab148e1e193bd67b。提取 0–373 帧 150 Hz 的 R.ASIS、L.ASIS、R.PSIS、L.PSIS 坐标及残差；移除其他标记、模拟通道和其他采集元数据，重建小型 C3D。masked.c3d 另外遮挡 R.ASIS 80–94、125–129、295–309 帧，L.ASIS 125–129 帧。两文件均沿用 CC BY 4.0；由真实坐标衍生的输出同样标注此来源。重建时复制 fetch.py 到空目录，安装项目依赖并运行 python fetch.py；只下载 ZIP 中央目录和指定成员，验证成员 CRC。

## V3 第二试次

2026-12-03 从上述同一公开 ZIP、同一 CC BY 4.0 许可与同一作者组取 WBDSc3d/WBDS02walkO01C.c3d。原始成员 SHA256 为 4f33ec162d162ce89fa688c266a561d9a3fd5ea93ffa52abc96b04688628f41e。pelvis02.c3d 仅保留第 0–445 帧（446 帧，150 Hz）的四枚骨盆点及残差。运行 `python samples/fetch.py --subject 02 --out fresh-dir` 可取回并重建；同一脚本使用 `--subject 01` 可重建原有两个文件。数据集名称、作者及许可见上。
