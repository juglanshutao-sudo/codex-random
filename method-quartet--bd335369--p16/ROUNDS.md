# 阶段记录

## V0 · 先查两处风险

目标为复核两个交叉特化的优先级和两层 around 的短路。用独立的小脚本手工列出 (0,1) 与 (1,0) 两个向量和四种 next 开关组合。运行 `python3 tests/v0_probe.py` 得到两组相反排序和四条轨迹，仅两个开关全开时出现 primary。此轮未实现声明解析、真正的方法调用及结果流转。[原始 stdout](evidence/v0.txt) · [脚本](tests/v0_probe.py)

## V1 · 从声明到重放

目标为从可编辑的通用函数声明解释一次调用，重放后核对包括错误在内的完整结果。实现了每维单继承树的检查、逐维择优、四组方法、显式调用栈、带值返回事件、结构化错误和记录回放。补写了纸签与借展展柜两个可修改的夹具，纸签另有手写的十个记录点与十九个进入、next 或返回事件作对照。

| 实际命令 | 观察 | 原始结果 |
|---|---|---|
| `python3 quartet.py run examples/exhibition.json --record evidence/exhibition-call.json` | 两层 around 和两项主方法都执行，29 个事件，结果“校样〈馆藏【器物［纸签］】〉” | [stdout](evidence/exhibition.txt) · [完整记录](evidence/exhibition-call.json) |
| `python3 quartet.py run examples/exhibition.json --order medium object` | 首选变为 paper-caption，它直接返回，vessel-caption 仍适用但未进入 | [stdout](evidence/reversed.txt) |
| `python3 quartet.py run examples/closed-case.json` | 只有 embargo 进入、记录、返回，共三个事件 | [stdout](evidence/closed.txt) |
| `python3 quartet.py run examples/exhibition.json --args Vessel Medium --record evidence/no-next-call.json` | 第九步请求缺失的 next，回报 no-next-method；实际轨迹止于该处 | [stdout](evidence/no-next.txt) · [调用记录](evidence/no-next-call.json) |
| `python3 quartet.py replay evidence/exhibition-call.json` 及 `python3 quartet.py replay evidence/no-next-call.json` | 成功调用与失败调用均重新计算并核对一致 | [成功回放](evidence/replay.txt) · [错误回放](evidence/replay-error.txt) |
| `python3 -B -m unittest discover -s tests -v` | 11 项通过，涵盖三参数、重复签名、最后的 next、记录篡改、1,100 层主方法链 | [原始输出](evidence/v1-tests.txt) |

本轮只实现单继承和字符串值等 README 列出的教学子集。V1 独立审查与随后改进待主写者编排。
