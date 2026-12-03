# P15 独立产品评审 · 四人两绳的分数舞台

## 不读说明的第一眼

先单独用 pdftoppm 将分派的 blind-half.pdf 第一页光栅化到 1150 像素，看到整页后立即写下观察，随后才打开 README、教师图谱或源码。标题、两种动作、三行口令与 STOP 很容易定位。只看卡能喊出 R、S、S，并用 1/2→−2/1→−1/1→0/1 逐步对数。纸面未画方场，也没告诉第五人站在哪一侧对齐纸的“上”；右上持绳者面对指挥时，其自身左右可能相反。卡上半页排完内容，下面还有画动作的空间。没有召集真人持绳，这些是屏幕上的 A4 纸面演练观察。

## 复演、算术与图纸

V1 冻结 `3684b219cbe0035780c6077d8ba71c637d62bc78`，项目树 `54cbe2ba900a0981b86f45698b81b673a5692e26`，16 个文件逐个比对 blob 后复验。独立评审，无作者参与。

```sh
python -B stage.py solve 1/2 --card /tmp/systems-p15-half.html --model /tmp/systems-p15-half.svg
python -B stage.py replay SSRSRSS --json /tmp/systems-p15-dance.json --sheet /tmp/systems-p15-dance.html --svg /tmp/systems-p15-dance.svg
python -B stage.py check /tmp/systems-p15-dance.json
python -B stage.py compare SSRSRSS empty
python -B stage.py compare R RS
python -B stage.py solve -3/2
python -B stage.py solve inf
```

盲卡生成与单独求解均只需 1/2。前三步造数为 1、2、−1/2；第 4 步为 1/2。接上 R/S/S 后回 0/1，原图仍有 5 个交叉。负数 −3/2 的续词是 SSRSS，无穷只须 R。R 与 RS 的原图相差一个同绳自交，分数都是无穷。把第 1 次 D 上跨 C 的记录反写为 C 上跨 D，check 以 2 拒收。0/0 同样报错。学生版 HTML 的可见文本有 5 个分数空格，未含数字分数或教师核对页。

以整数 2×2 矩阵左乘计算射影分数，独立维护 NW、NE、SE、SW 的人员排列，逐个核对 0–10 步的全部 2047 个词的分数、站位和历次交叉的上下者。对所得 101 种分数加四种新值共 105 种再施加求解器的正向续词，均严格回到零。另对 127 个短词检验有理分数的奇偶分类：分子偶时 NW–NE 同绳，分母偶时 NW–SW 同绳，其余时 NW–SE 同绳，全部相符。

以 900 像素光栅化并逐页查看 dance.pdf。前两张按步分格，断口足以分辨上下。终场原图按 NW/NE/SE/SW 为 B/C/A/D，五个交叉的发生顺序分别为 D/C、C/D、C/B、C/A、A/C（先写上跨者）。第三页左图与该记录一致。右图从规范水平态重新生成 A/D/C/B，绳的上下颜色也换了。原文解释了固定边界位置的数学等价，学生在现场仍需要一个自己可以直接达到的终场目标。九个本地 README 链接对象均存在。外部原讲义给出当时右上举绳跨过右下，以及负数换位、正数转位的口令。[Tanton 讲义第 2–3 页](https://reuf.aimath.org/assets/session-materials/JTantonRationalTangles.pdf#page=2) · [有理缠结分类原论文](https://arxiv.org/abs/math/0311499) · [reSolve 教学序列](https://resolve.edu.au/v84-sequences/rational-tangles)

## 重要改进与复测

**P1 · 固定四个端点后，教师核对页应给本组实际收绳目标。** 主示例的终场水平绳应是上面 NW·B—NE·C 的赭绳和下面 SW·D—SE·A 的青绳；V1 右图令四名学生和两条绳换了身份。如果给规范代表保留默认标记，请另配本组固定站位的整理后图。若提供局部整理步骤，应让每一步保持四角与绳色、标明正在收回的局部。验收 SSRSRSS 要求同组整理前后四个角及端点颜色完全相同、原图五交叉与水平目标零交叉清楚区分。再测 RR，两张图均为零交叉而四人已移半圈。

**P2 · 把盲发卡的动作方位固定在纸面。** 在卡上画不带历史的方场俯视图，标注指挥观察侧/北向、S 中哪一位走上方及下穿断口、R 后从 NE 到 NW。换位示意只用四角，保留“仅凭分数”的玩法。小组仅凭这张纸应能指认谁是 NE、下一步谁上跨谁以及怎样停手。超长口令也要检查打印分页。

**V1 判定：算术、演算与记录通过，纸面终场对照需改进。** 实物中的绳圈成功收回、第五人能否独立带领陌生小组，仍待真人课堂试验。
