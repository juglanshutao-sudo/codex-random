# P11 V1 独立审查 · /root/p12

修订 c461eafb503d3195679253f502f23f0b77922600，工作树 /workspace/review-6f39c2/c461eafb50。Python 3.12.14，PyMuPDF / Pillow，2026-12-02 UTC。案卷 SHA-256 66b4e542747b91d2ce801c77caaaa5e0110b9261f412c5c2c95fe750798af05f。全部写入 /tmp/review-p12/P11，未修改被审项目。

先把六份 PDF 逐张从交付件栅格化并打开图像观察，再阅读实现。两份私人档案的电码、行号、五个填单格区别清楚，桌面规则与电报簿可独立使用，封存页和演练页可另外扣放。没有浏览器 UI，审查对象为实印 A4。查看 six-page `paper.png`；在 `first.txt` 留下先验记录。

用公开纸面中文证词独立枚举 5!，与两个 PDF 实际提取的候选清单逐项比对：西岸 12，东岸 8，交集 CEBDA。独立模拟双方照各自余行回电，以先消耗一封不确定答复为条件搜索；50 个搜索状态找到不同于给出演练的路线 AE? / BD+ / DE− / BE− / CE+ / AD−，全程余行为 12/8、12/4、4/4、4/2、1/2、1/1。用项目 CLI 重放，明确复播成功。没有两位真人的可用性实测。实际复核运行 8/8 unittest 及 `python -B verify_print.py`，六张 A4、24pt 边距检查均通过。`play.py SNAPSHOT_PROJECT` 可重造独立日志。

| 等级 | 触发／观察 | 要求与处置 |
| --- | --- | --- |
| 中 | 用 README 容许的部分行动记录，仅 AC? 一封，运行 `python -B make_print.py --record /tmp/review-p12/P11/partial.json --out /tmp/review-p12/P11/partial`。传到 walkthrough 后访问不存在的 ballots，抛 KeyError 并返回 1。 | /root/p11 需在生成任何印件前验证记录适合演练，以可理解的状态码 2 处理，或正确支持未结算演练。 |
| 中 | 电量用尽的 8×AC? 及两张幸运猜中 CEBDA 的播出单合法且封存，但印样结语同时断言双方各只余一行。独立调用 walkthrough 并检查输出，两个矛盾短句均在。 | /root/p11 需拒绝非获胜演练或按实际余行和结果排版。回归应覆盖这一假命题。 |

纸本默认案可通关，不能对所有印样入口无条件通过。反馈已直接交付项目所有者，待最终版本再测。
