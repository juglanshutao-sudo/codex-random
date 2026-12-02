# 颗粒年鉴 · V3 独立终验

任务 20261201-deda2bae:/root/review_works，未参与项目实现。冻结提交 `8d4f25592a19b2b9db3546e697d42156ff6dd2b1`，项目树 `c05768cfc5771a4d2730580183fe5df82af2b817`。

独立复验通过。Linux、CPython 3.12.14、NumPy 2.3.5、FFmpeg/FFplay 7.1.5。V3 的三章、新增起音对照和改谱链可按冻结版本重演。

- 在改名后的项目副本重新读取 M3U8，用 FFplay 播原声、三章、密度窗型对照和新增起音对照的完整音频。SDL disk 后端写出实际样点；仅剔除驱动首尾零采样后，六条均与源 PCM 逐样点相同。《退水刻度》捕获 674142 个非零声道采样，新对照捕获 85692 个。见 final-playback.txt。这里没有实体声卡，结论限于数字播放与成品波形。
- 通过公开 CLI 重演，10 个文件与发行版逐字节相同。第一章 7–9 秒事件数仍能按改谱从 23 减至 7；另两章保持原音。48kHz、4 倍倒放、半秒粒、硬左声像的 79 粒通过边界测试，错误谱能指出 01-rime.points[1].at。见 final-independent.txt。
- 运行 evidence/edit_checks.py 与 evidence/verify_attack.py。新增三格对照使用同一源段，独立解析包络的 PCM 最大误差为 0 LSB，能量重心分别为 86.17、143.74、199.08ms。第三章 128 个事件的起音从 0.84937 变到 0.13634；移除该谱控后重新生成的第三章恢复 V1 原哈希。见 final-regression.txt。没有发现本次改动引入的阻断缺陷。

## 普通克隆复现

在含本批评审档案及冻结提交的仓库根目录执行。以下只把指定提交的单个项目解出到临时目录，评审脚本从当前交付版读取。所有脚本保留无参数时读取原快照的用法。本次实际另复制到 `/tmp/deda-works-v3/relocated/score`，以该新路径作为参数重跑下列关键复核。

```sh
revision=8d4f25592a19b2b9db3546e697d42156ff6dd2b1
project=grain-almanac--deda--p11
checks="_lab/batches/20261201-deda2bae/reviews/P11"
test "$(git rev-parse "$revision:$project")" = c05768cfc5771a4d2730580183fe5df82af2b817
work=$(mktemp -d)
git archive "$revision" "$project" | tar -x -C "$work"
python -B "$checks/final-independent.py" "$work/$project"
python -B "$checks/final-playback.py" "$work/$project"
```
