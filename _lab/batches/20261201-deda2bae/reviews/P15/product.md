# 逐格曝光单 · V1 独立产品评审

评审任务 20261201-deda2bae:/root/review_works，未参与设计或实现。冻结提交 8113e6167c809dba848605f67b36c4e07bab119a，项目树 993b0f7f1c6f134b5fce8434914cc40da4d27d09。真实画面盲审见 visual.md。核对登记、源码、摄影表、图稿、参照与说明书 §8–10。Linux、CPython 3.12.14、Pillow 13.0.0、FFmpeg 7.1.5。

**结论。** 原始作品的摄影表、改表重拍、逐格账目及可播放导出全部得到支持。发现 CSV 语法错误定位缺口，已交负责人 /root/p15。V1 对所有输入错误都能定位到行的承诺只获得部分支持。

- 从快照运行 `python -B checks/probe.py` 与 `PYTHONDONTWRITEBYTECODE=1 python -B checks/replay.py`。V0 的常规 Pillow 编码把三格合并成两格；V1 改用每格 fcTL 等记录，真保留了重复格。shoot.py 的 load 逐层展开保持与清除，composite 用 source-over，render 在变动矩形内执行 SOURCE 替换，每格写有理数时间，publish 分阶段落盘。两层半透明合成的 RGBA 为 (73,33,134,192)。
- 在评审目录运行 `python -B independent.py`。将 demo 复制到中文名新目录，从另一进程运行 check、render。32 格、12fps、四层与十七张画稿；预览与发行品逐字节一致。使用 FFmpeg 以原帧率输出全部 RGBA，与逐格 PNG 及账目比对，得到 13492224 字节，SHA-256 3342bc03362c985ab398fc94c66889077edc70fc43b447ac07a3748c42b485f6。重开摄影表，将第五格 light 改为空，第六格继续保持，FFmpeg 再解码后画面变化严格限于 5、6 两格。
- 独立构造 3×2、119fps 的五格镜头，只改右下角单个半透明点，依次为空、换画、保持、清除、保持。FFmpeg 逐格输出与静态帧相同，右下原值 (130,20,70,100) 正确保留两格，清除后保持全透明；最后结束时刻是 5/119 秒，带逗号备注也保持原意。旧输出目录受保护；第 3 格缺图时报出层名和格号，未留下半成品。命令与原始结果在 independent.py / independent.txt。
- 异常反例为演示表第 7 格的 note 放入未闭合引号。shoot.py 的 csv.reader 抛错，末层统一处理后只给出「摄影单错误：unexpected end of data」，没有格号。数据安全与已完成作品不受影响，但长表中难以找到起始坏行；建议遍历 CSV 逻辑记录时保留当前格与物理起始行，补齐此类语法异常的上下文。V1 尚未复验修正。
- 对照 OpenToonz 的分层单元格与重复曝光、Krita 的姿态和补间制作流程，以及 W3C PNG 3 的 fcTL 有理延时、混合与清除。离线工具保留对位、引用、定格及再拍工作流；画笔、洋葱皮、拖动时间线与剪辑仍在原绘图工具。精确保持格与第三方解码得到实证。[OpenToonz Xsheet](https://opentoonz.readthedocs.io/en/latest/working_in_xsheet.html) · [Krita 动画](https://docs.krita.org/en/user_manual/animation.html) · [PNG 3](https://www.w3.org/TR/png-3/#fcTL-chunk)
