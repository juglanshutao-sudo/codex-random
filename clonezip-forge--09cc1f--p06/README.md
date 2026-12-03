# 街机分卷归档台 · Clonezip Forge

V3 已通过独立复验。[独立终审与冻结版本](REVIEW.md) · [演示或实验产物](evidence/rebuilt/audit.json)

从自己持有的 MAME 分卷 ZIP 中重建一台机器所需的 ROM，按 listxml 的成员名交付可复核的单机 ZIP。收藏者指定模拟器版本对应的 XML、目标机、已知来源 ZIP 与新目录。工具逐片解释选中来源和失败原因。

## 设计与验收

- 目标机清单决定输出文件名与内容。来源范围包括目标、cloneof 和 romof 祖先。同一来源可显式提供多份本地卷。须用真正的父/子机器名标注各卷。
- 先找目标名，再找 merge 名，再按内容认领别名。独立计算长度、CRC32 与 SHA-1，保留同名错版证据。完整打包后重开 ZIP 验证每一片。
- 支持带 SHA-1 及 CRC 的平面 ROM ZIP。带数据的外部设备、CHD、BIOS 选择、样本音频、未转储芯片、来源关系或设备清单缺失均须阻断成功包。无外部数据的设备须由清单证明。父集自己的独占芯片不应进入目标。
- 验收以自制父/子、改名片、错版本、缺片、CHD、设备等边界和原生 MAME 复核为准。官方 Super Tank 原包基准须先通过，拆成两份后重建，隔离 rompath 再次运行 verifyroms；只在本地暂存游戏数据。

## 参照

- MAME 对 split 与 parent/clone 的说明决定了按目标机重建的范围。[About ROM sets](https://docs.mamedev.org/usingmame/aboutromsets.html)
- MAME 的按名及 CRC 搜索规则解释了为何需要记录内容相同的改名片；本工具额外核对 SHA-1。[How MAME finds its data files](https://docs.mamedev.org/usingmame/assetsearch.html)
- Libretro 的街机指南区分 non-merged、full non-merged 和 BIOS。输入包含不可满足的外部资产时应保留阻断原因。[Arcade getting started](https://docs.libretro.com/guides/arcade-getting-started/)
- make-mame-zip 的作者描述了仅挑选少数游戏的操作需求。此处将逐片可追溯性列为交付物。[make-mame-zip](https://github.com/janlarres/make-mame-zip)
- 官网授权说明约束真实样本的获取与再分发。仓库只随附原创 fixture 和原生校验记录。[MAME 官方 ROMs](https://www.mamedev.org/roms/)

## 使用

Python 3.9+，只用标准库。以下为项目目录内的命令，输出目录须尚未存在。示例输入由 `examples/make_demo.py` 生成，所有芯片内容均为本项目原创短句。

```sh
python3 clonezip.py --xml examples/input/list.xml --machine clockj \
  --source clockj=examples/input/clockj.zip --source clock=examples/input/clock.zip \
  --out my-clockj
python3 -m json.tool my-clockj/audit.json
```

clockj.zip 含三个按目标名排列的成员。boot.u2 来自子卷，tiles-j.u4 取父卷 merge 名，pattern.u8 的同名片摘要错误，最终选用父卷的 blue-label.bin。审计同时记录预期和实测大小、CRC32、SHA-1、来源标签、归档路径和成员序号。输出 ZIP 的 SHA-256 可直接核对。归档允许存在重复文件名，序号从零计数。重复命中时以标签类型、目标／祖先次序、输入次序、成员序号选择。

对自有实际套件，使用同版本的可执行程序准备整个清单并检验结果。示例机器及路径须换为本机已有的分卷。筛选清单也可以使用，前提是保留祖先、设备的全部定义。

```sh
mame -noreadconfig -listxml > mame.xml
python3 clonezip.py --xml mame.xml --machine puckmanf \
  --source puckmanf=/media/roms/puckmanf.zip --source puckman=/media/roms/puckman.zip \
  --out offline-puckmanf
mame -noreadconfig -rompath offline-puckmanf -verifyroms puckmanf
```

退出 0 表示已重新打开并逐片通过，1 表示阻断（见新目录中的 audit.json），2 表示参数或输出错误。仅生成平面成员名，以 DEFLATE 压缩 ZIP。成员在读取及打包时各验一次。CHD、需外部固件的设备、样本音频、软件清单和多 BIOS 模型超出本版范围。尚无全库吞吐基准。clock/clockj 为虚构机器。

## 验证与复现

```sh
python3 -B -m unittest discover -s tests -v
python3 examples/v0_probe.py
python3 examples/make_demo.py new-original-input
```

阅读非商业使用条款后自行取得 Super Tank ZIP，提供同版本 MAME 可执行程序。实验在临时目录完成原包验证、分卷、别名恢复、删除原包和分卷后对重建包的原生验证。脚本输出 JSON，临时游戏数据自动清除。[Super Tank 官方发布页](https://www.mamedev.org/roms/supertnk/)

```sh
python3 examples/native_demo.py --mame mame --zip /path/to/supertnk.zip
```

[实测阶段记录](STAGES.md) · [官方样本核对单](evidence/native.json) · [原创三片样本的审计](evidence/rebuilt/audit.json) · [自测结果](evidence/tests.txt)

存在 CHD 等无法打包的依赖时，可解析的常规 ROM 仍列在审计中。对目录中与名称无关且大小或 CRC 不可能匹配的条目，程序跳过解压。已选成员始终核验实际数据；扫描统计见 audit.json 的 scan。用 `python3 -B examples/scan_study.py` 可以重建带 384 个干扰芯片的负载。[版本对照与原生验证](STAGES.md)
