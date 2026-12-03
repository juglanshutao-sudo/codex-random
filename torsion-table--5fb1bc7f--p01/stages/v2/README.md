V2 针对三份 V1 评审提出的刚度与转角选型差距。原入口在 12.8∶1 下只输出原始误差和 J 阈值；新增回归用例在 V1 上报告两个文件缺失和一个命令行参数缺失。实现后 3 项新增、6 项原自检通过。附加扫描分别定位 J、定载转角的容差交点，单位级数分母分开使用；零载荷转角返回 undefined_zero_torque。原协议的 raw.csv、summary.json 与 V1 用 cmp 确认逐字节相同。V2 阈值连续搜索限于简单薄带方法。

冻结源码、用例和入口在 source.tar.gz，可在空目录解包后运行 python verify.py 和 python verify_selection.py。SHA256SUMS 对应 V2 源码，项目根目录后续版本会继续变化。原始终端见 ../../results/v2/，split/zero 仅保留本阶段新增的判断报告。
