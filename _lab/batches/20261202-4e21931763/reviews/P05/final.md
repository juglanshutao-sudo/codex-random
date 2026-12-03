# P05 · 原独立评审最终接受

评审者 /root/practical_review，2026-12-03 UTC。冻结提交 ff7c532e49c0aa42a46444595af64c431d85aa77。独立用 git archive 提取单项目子树。**接受 V3。**

先读两张新图。Deer Creek 版现在可从 10 号引线找到原站 9、20 ft 尺距、1.3 ft 水深和 +3.37454 ft³/s。手算图的 04 对应 W，显示 8 m、1 m、−0.2 m³/s，流量柱在零线下方。两图交代了下游为正，灰阶阅读仍可按符号辨向。V1 截图无法逐站复核的问题已关闭。[冻结截图摘要](final-evidence/screenshots.sha256)

从现场 CSV 新建图版，程序逐项把两份 SVG 中 30 行和 4 行的四项数据与独立读取的 CSV 对应。原 Decimal 复算仍为 59.761145 ft³/s。另造 B 站深度翻倍且双点均速减半的更正，宽度不变，交接单正确拆出 +6 和 −6 m³/s，站差和全断面净差均为零。缺少一项点速时不发布目录，修正后同一目标重试成功。14 个随附测试和原独立复核通过。[独立脚本](final-evidence/check.py) · [实际结果](final-evidence/independent.txt) · [回归结果](final-evidence/regression.txt)
