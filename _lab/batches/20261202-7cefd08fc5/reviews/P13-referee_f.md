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
