# 一剪值半步

同是一条一蓝一红的茎，把蓝边放在地面，局值是 **+1/2**，蓝方先走或后走都能赢。把红边放在地面，局值变成 **−1/2**，胜者也随之转换。两局相差整整一个单位。剪掉脚边之前，先猜顶端那条边会不会一起掉落。

## 上手

在本目录使用 Python 3.9 或更高版本，仅依赖标准库。

```sh
python -B cut.py examples/BR.json
python -B cut.py examples/RB.json
python -B cut.py examples/BR.json --play foot
python -B cut.py examples/brace.json --play foot
```

前两条命令给出每色合法着、剪后的局值和最优选项。后两条剪同名蓝边。单茎的红色顶边 `tip` 会跟着落下。加一条从顶端到地面的蓝色 `brace` 后，剪同一条 `foot`，红边仍然接地。加支撑后的三个合法首着和括号可在 [实际运行记录](evidence/v1.txt) 对照。

## 读懂一个回合

蓝为 Left（B），红为 Right（R），交替剪自己的边，轮到自己时无边可剪就输。报告中的胜者分别假定蓝方、红方当前先走。左选项最大值与右选项最小值构成开区间，局值是区间中 Conway 意义下**最简单的二进有理数**。在 `brace` 中两界为 1/2 与 2，因此局值是整数 1，中点会给出 5/4。负值意味着红方两种先后手都能赢，零值意味着后手能赢。★ 标出所有使己方余值最优的剪法。同一局里也可能有其他能赢的剪法。

```sh
python -B cut.py examples/crowned.json
python -B cut.py examples/crowned.json --play west --play foot --certificate /tmp/ground-cut-cert.json
python -B verify.py /tmp/ground-cut-cert.json
```

这次回放从值 −1/2 的带冠三角开始。蓝剪 `west` 后，余下的顶边仍通过 `east` 接地。红剪 `foot` 随即带走 `east` 和 `roof`，留下空局轮到蓝走。每一步列出主动剪掉的边及被动掉落的边。交替剪法可以重复追加 `--play ID`，用 `--first R` 改为红先。可直接查阅 [回放](demo/replay.txt) 和 [完整八局面证书](demo/crowned-certificate.json)。

## 录入自己的图

```json
{"ground":["g"],"edges":[
  {"id":"foot","u":"g","v":"a","color":"B"},
  {"id":"tip","u":"a","v":"b","color":"R"}
]}
```

保存为 `my.json`，执行 `python -B cut.py my.json --json`。地面可含多个节点，节点名及唯一的边 ID 均为非空字符串，边为无向边。允许平行边、自环和两个地面节点之间的边。开始时统一移除未接地的边并逐一报告。示例目录还含 [带平行支撑](examples/parallel.json)、[含游离边和自环](examples/loose.json)、[两个独立分量](examples/sum.json) 与 [空局](examples/empty.json)。表内位掩码的最低位对应输入的第 1 条边，每条着法附 `next` 余局掩码；核证器从原图及回放验证每个可达状态。

## 实验与边界

```sh
python -B tests/pilot.py
python -B -m unittest discover -s tests -v
python -B experiments.py
python -B verify.py demo/crowned-certificate.json
```

实验按边数穷举根固定的所有 0–4 边连通简单标号图、每种红蓝染色，共 2,391 个。比较基线为蓝边数减红边数的符号。不同标号保留，计数无法解释的最小双例就是 BR/RB。若把“上方”精确定义为简单路径 g–a–b 的第二条边，两边图中剪第一条必掉第二条。三角形添加第三条边 g–b 后第二条可存活。平行支撑也另有样例。这些最小值限于上述建模规则。长度 0–9 的 1,023 条单茎与 Berlekamp 短串编码逐一对照。见 [枚举原始结果](evidence/census.txt) 和 [参考依据](SOURCES.md)。

一般图最坏有 2^m 个局面。最多接收 18 条输入边，默认记忆化上限 32,768 个局面，可用 `--limit N` 改至 262,144。输入上限计入初始悬空边。达到限额仍有待求局面则退出 2，不输出估计值。证书会逐状态逐着存储，宜从小图开始。BR、平行支撑等为自建教学输入，IIT Bombay 的六个金标准按图独立录为拓扑与颜色。仅适用有限、正常玩法的两色图。

## 同一个三角，蓝剪哪条会输

[选择题](examples/choice.json) 有一蓝一红两根脚边，蓝色横梁连接两根脚边的顶端。蓝先，两条蓝边都合法，剪任一条都只移除一条边。先预测哪一刀能把胜势留给蓝方，再逐条回放。

```sh
python -B cut.py examples/choice.json --play blue-foot
python -B cut.py examples/choice.json --play crossbar
```

|蓝首着|余局|接着红先，双方最优时的胜者|
|---|---|---|
|剪蓝脚|红脚托蓝梁，值 −1/2|红|
|剪横梁|独立的一蓝一红两脚，值 0|蓝|

核对 [两条决策分支的实际输出](demo/choice.txt)。对照更大的实例时，可运行 `python -B cut.py examples/berlekamp-four.json`。Berlekamp 论文图 1 的四茎共 14 边，计算得到界 −1/8、+1/8，局值 0，访问 360 个局面。

[规模实验](evidence/limits.txt) 以 `python -B tests/limits.py` 复现。同样 18 条蓝边，串成一根茎只访问 19 个局面；各自接地时，默认存满 32,768 个局面后中止。12 条边各自接地能精确求值，访问 4,096 个局面。证书应保存到独立于输入图的路径。同一文件、软链接和硬链接别名均会被拒绝。
