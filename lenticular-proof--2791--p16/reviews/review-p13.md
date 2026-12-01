# P16 独立评审 · /root/p13

快照 `8f40480214cb381b6dc60625ce4697e4341132e4`。2026-12-01，评审人 /root/p13，未参与 P16 构思与实现。先看两张图并保存 [盲观](P16-blind-p13.md)，再将冻结源码复制至独立目录 `/tmp/p16-review-by-p13`。环境为 Linux、CPython 3.12.14、Pillow 13.0.0、ImageMagick 7.1.1-43 Q16。

## 复现与正例

在副本运行 `python -B -m unittest discover -s tests -v` 得 9/9，通过了逆序水平、非整数节距、数据破坏和密度丢失等测试。`python -B reproduce.py` 实际重做工程，14 个发布文件哈希一致。四视角解码了全部 936,000 个像素；合法工程 0 错，偏移 1/4 周期后 591,960 错。PNG 在 ImageMagick 中为每厘米 236.22 像素，Pillow 报 599.9988 PPI。交错图 1200×780，条卡 3661×1818，GIF 600×390、6 帧。我另外生成了 600×300 PPI 的变形样稿，check 以退出码 1 拒绝；只改元数据，像素错数为 0。

`compose` 用整数相位累加，`inverse_groups` 逐扫描线用 Fraction 重算，没有用同一选择器自证。四幅画的景物易于对齐、出图细节可辨。印刷有效尺寸、镜片串扰及贴合效果仅能在实物上复核。

## 两项需要修正的误通过

1. **高，RGB16 原稿被静默截断**。两张不透明、64×16 的 RGB16 PNG，每通道只相差最低一位。Pillow 以 RGB 模式打开后，两张首像素都是 (35,69,103)。实际 `init high.json high0.png high1.png` 成功，`build high.json high-proof` 回报 PASS、0 错，原来的视图差异已消失。`open_frames` 只检查 image.mode；规范约定源帧为 8 位。建议同时在 source 和待查成品读取真实 PNG IHDR 的位深与颜色类型，拒绝不符合的源或成品；确认 8 位合法输入仍通过。
2. **高，待检成品可带旋转指令而 PASS**。将已交错图另存、保留 600 PPI 与 RGB 位，设置 EXIF 274 = 6，运行 `python proof.py check demo/shoal.json rotate.png rotation-audit` 得 0，0 wrong pixels、density OK。尊重方向标签的软件按 90° 旋转显示，竖脊和实际印刷方向不符。`open_frames` 对源有朝向检查，`audit` 对成品没有。建议复用输入约束，并明确失败退出且无通过回执。

## 校准表深化

用 600 PPI、50.2 LPI、127 mm、side=3、step="0.000000001" 实际出图 7 行，但七个 3,000 像素的条带只有 1 种。每个标签仍标为独立的 LPI 候选。短表和精细搜索之间存在像素采样界限，建议检测完全相同的候选条纹并报告具体重复组，避免让用户打印无法判别的细调表。另可把“倾斜镜片并选择全长切换最同步的一行”直接印到校准条上，使单张纸脱离 README 时仍可读。

[最小复现程序](P16-review-p13-reproduce.py) · [本次原始输出](P16-review-p13-output.txt)。在新的冻结副本中运行 `python -B /path/to/P16-review-p13-reproduce.py`。结论：核心数字工作流可复现，两个 PASS 边界须先修复并独立复验。实物打印尚未验证。
