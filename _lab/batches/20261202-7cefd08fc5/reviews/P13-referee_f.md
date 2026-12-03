# P13 续算剧场独立评审

评审 ID 为 referee_f，角色为普通项目独立评审。被审版本为 V1，提交 `bbcab31b`。这是离线 CLI。评审在冻结目录副本上执行，重开 JSON 输出，并检查 room.py 的 dispatch、invoke、reply 和词法环境处理。

## 实测

- `python -B verify.py` 通过，forward 返回 2225，两次 reply 为 1112 和 1113。自写请求树解释器将运算请求表示为「参数、后续函数」，通过函数组合逐层转发，未调用被测程序的求值器。种子 179003 生成 48 组嵌套处理器，覆盖丢弃、单次及双次恢复、子句重新发出操作。逐个通过 `room.py FILE --json` 运行并重读文件，48/48 个最终整数吻合。
- 自构程序可用以下命令复现。给两个处理器的 return 增加 0，是为了让每份保存的样例及预算步数完全一致。

```sh
python - <<'PY' > /tmp/ref-f-effect.json
import json
v = lambda n: {"var":n}
k = lambda n,x: {"resume":[n,x]}
a = lambda l,r: {"add":[l,r]}
op = lambda name,x: {"perform":[name,x]}
h = lambda body,name,cl: {"handle":body,"return":["r",a(v("r"),0)],"ops":{name:["p","k",cl]}}
print(json.dumps(h(h(a(op("a",10),op("b",3)),"a",k("k",v("p"))),"b",a(k("k",1),k("k",2)))))
PY
python -B room.py /tmp/ref-f-effect.json --json > /tmp/ref-f-effect-trace.json
python -m json.tool /tmp/ref-f-effect-trace.json
```

程序应得 (10+1)+(10+2)=23。实际输出 23，预算 1–51 均返回 budget 故障，预算 52 首次成功。两次外层恢复正确复制了内层返程帧。

## 未闭问题及复验条件

1. 一次内层恢复有两个不同答案。原始事件序列为 capture k1=10、resume k1.1=10、capture k2=3、resume k2.2=1、reply k1.1=11、reply k2.2=11、resume k2.3=2、reply k1.1=12、reply k2.3=12。k1.1 的两条 reply 都合理，但当前记录没有列出正在返回的外层分支，按调用号汇总会丢一个答案。面向课堂读者应解释为何能多次返回，或给出分支归属。复验时逐条检查 11 与 12 各自属于哪次外层恢复，并核对总值 23。
2. 对操作名的错误定位过宽。执行 `echo '{"handle":0,"return":["r",0],"ops":{"good":["p","k",1],"bad/name":["p","k",2]}}' | python -B room.py - --json`，返回路径 `/ops`，消息只写 expected an identifier。在长操作表中无法定位哪一个名称出错。复验期望错误路径定位至 `/ops/bad~1name`，或直接给出出错键。

以上两项已发回负责人。48 个生成样例是有限交叉验证，未证明一般程序都正确。

## V3 独立复验

复验提交 `a15e2a38`，评审 ID 为 referee_f。用冻结副本重新运行原 48 项请求树、原返程反例和错误操作名。48/48 个返回值吻合。原程序 52 步返回 23，调用 1 的两个 reply 分别有 `enclosing_calls:[2]` 和 `[3]`，值各为 11、12。bad/name 的错误路径为 `/ops/bad~1name`。两项 V1 问题均关闭。

`python -B compare.py --file clonedreply.source.json` 给出 23 和 9 个匹配事件。另选种子执行 `python -B compare.py --seed 39173 --count 641`，得到 465 个整数、176 个错误、8 个包含重复返程的案例，零差异。README 的 `python -B verify.py` 在该副本完整通过；参考解释器对课堂规模且结构良好的输入可用。

新增差分文件入口在重复键输入上与正式 CLI 有一处边界差异。将 `{"add":[1,2],"add":[4,5]}` 保存为 duplicate.json，`python -B room.py duplicate.json --json` 退出 1，消息为 duplicate JSON member 'add'。同文件执行 `python -B compare.py --file duplicate.json` 却退出 0，输出 agree: ('value', 9), 0 matching semantic events。该输入超出 README 对差分器限定的结构良好域，但工具会对相同文件给出冲突的成功信号。建议统一两入口对重复 JSON 键的诊断。这项已单独回报；原语义与教学目标通过。

## V4 独立复验

复验提交 `2f4e148c`，评审 ID 为 referee_f。对 V3 原文件分别运行 `python -B room.py duplicate.json --json`、`python -B compare.py --file duplicate.json`，两个入口均退出 1 并报告 duplicate JSON member 'add'。再用嵌套对象内字面 add 与转义后的同名键复核，两个入口均拒绝。把同名键改放到两个兄弟对象后，两个入口退出 0、结果均为 12。V3 重复键差异关闭。

`examples/forward.json` 的两入口分别给出 2225 和 5 个匹配事件。用本报告的分支反例得到 23 和 9 个匹配事件，内层两条 reply 仍为 (11,[2])、(12,[3])。`python -B verify.py` 的九组文件边界检查通过；README 的 `python -B compare.py --seed 20261203 --count 512` 得 376 个正常值、136 个语义错误、零差异。

额外种子暴露出批量差分的使用限制。`python -B compare.py --seed 455191 --count 330` 在索引 329 遇到未捕获的 RecursionError，整批退出 1。该生成项序列化后为 953 字符，显式栈机器在 100000 步预算内执行了 29438 步，产生 10840 个事件，结果为 −71936。在独立测试进程提高 Python 参考解释器的可用递归深度后，同一程序的两种语义吻合。主求值器、重复键修正及文档默认种子均通过。任意种子的生成器仍可能选到超过参考模型默认宿主栈的程序；建议将超限案例连同 seed/index 单列，或使参考解释器无须逐层占用 Python 栈。该限制已回报负责人。

## V5 终审

复验提交 `bc814f99`，评审 ID 为 referee_f。通过 `python -B compare.py --seed 455191 --case 329` 取回前次中断的同一源码。默认 Python 递归设置下，送入 `python -B room.py - --steps 100000 --json` 得 −71936、29438 次转换及 10840 个事件；送入 `python -B compare.py --file -` 返回同一值并逐项核对全部 10840 个事件，退出 0。`python -B compare.py --seed 455191 --count 723` 完成最初尝试的整批 723 项，525 个值、198 个语言错误、零差异、零未比对。V4 的递归中断关闭。

将前八个案例分别导出并单独交给 `compare.py --file - --tree-steps 100`，仅索引 4、5 返回未比对，索引 6 的未处理操作及索引 7 的值 −5 均取得双方结果。批量执行 `python -B compare.py --seed 455191 --count 8 --tree-steps 100` 退出 1，汇总 attempted=8、compared=6、uncompared=2、mismatches=0。输出明确列出种子、超限索引及预算，没有把超限计为成功。

另输加法 12+(−3) 得 9；两个解释器对未处理操作和未绑定变量分别定位到 /let/2/add/1 和 /add/1。重复 add 键在两个文件入口均被拒绝，返回码 1。`python -B verify.py` 全部通过。最终判定为通过；本评审已报的所有问题关闭。较小预算仍可能使个案无法比对，终态与退出码已能如实表达这一情况。
