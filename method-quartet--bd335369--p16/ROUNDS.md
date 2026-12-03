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

## V2 · 定位回放记录的差异

独立 V1 评审用布尔 false 替换了首个事件深度中的整数 0。按评审中的 Python 代码生成 bad.json，执行 `python3 quartet.py replay bad.json --json`，冻结版如实退出 2，只提示多个可能发生差异的部分。V2 对同一输入返回字段路径 report.events[0].depth、存档 false 和重算 0，退出码仍为 2。增加对象字段和数组元素缺失、显式 null、带标点字段名、类型差异的回归检查。对象按键排序、数组按下标顺序定位第一处失配。[独立意见和复现输入](reviews/system-v1.md) · [修前原始输出](evidence/v2-before.json) · [修后同案输出](evidence/v2-after.json)

在 V2 执行 `python3 -B -m unittest discover -s tests -v`，12 项通过。此轮解决首处分歧的定位；多处改动需修复首处后再次回放。[原始测试输出](evidence/v2-tests.txt)

## V3 · 给调换优先序的两个调用找出因果依据

原先学习者要分别打开两份长轨迹，才能判断交叉特化为何换位。借鉴 MRO Atelier 的两版对照，增加 compare，在同一组类型下给出两个实际调用、组内首个换位及两侧首次不同的参数和距离。运行 `python3 quartet.py compare examples/exhibition.json --order medium object` 可看到首个换位在 primary 第 1 位；纸签先执行后直接返回，器物包装消失。[比较实录](evidence/v3-compare.txt)

为核验解释器与实际 CLOS 的边界，独立编写 SBCL 原生类和方法，并另写 JSON 版本。用 Debian 的 SBCL 2.5.2 测试 xy、yx、around 截断、单主方法、缺 next、缺主方法、只有截断 around 和空泛型八个案例。两个正常交叉调用分别产生 10 个和 9 个标记，返回 <[A(B)]> 和 <[B]>；其余六案合计 9 个标记。四个错误案例分别得到三种原生条件，尤其只有截断 around 的场景在进入方法体前就报缺主方法。全部 28 个标记的内容和顺序及八个结果与模型一致。[原生运行输出](evidence/v3-native.txt) · [逐案对照](evidence/v3-live-check.txt)

在装有 SBCL 的环境执行以下命令。使用仅临时解包的 Debian 可执行文件时，可在最后一条添加 `--core /path/to/sbcl.core`。Python 项目本身继续只依赖标准库。

```sh
python3 -B -m unittest discover -s tests -v
sbcl --script tests/native-quartet.lisp
python3 -B tests/check_native.py --sbcl sbcl
```

14 项测试通过。原生对照覆盖上述固定调用和方法体标记。条件名映射绑定 SBCL 的观察结果，完整 ANSI Common Lisp 的泛型函数协议、其他 Lisp 实现和全部输入空间仍超出验证范围。V3 作者自验完成，等待绑定冻结提交的独立终验。[完整测试结果](evidence/v3-tests.txt)
