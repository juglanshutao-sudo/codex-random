# P15 独立评审 · V1

评审人 /root/p16。2026-12-03；协调方提供的 V1 版本为 46209b37218bc7d3f2fb082f26636992ed0b53b9。在该工作树核对 evidence/v1-sha256.txt 的 14 项全部一致。用户入口为本地 CLI。没有修改产品源码。

**结论：需修正一个引导选择边界。** 严格模式的地面匹配、重复变量一致性、头重叠优先于前提检查、兄弟目标重复、求解预算与成功证据的篡改拒绝都得到实测支持。GHC 手册的两个重叠头先按头匹配而忽略上下文，行为吻合该课程模型。[GHC User’s Guide §6.8.8](https://ghc.gitlab.haskell.org/ghc/doc/users_guide/exts/instances.html)

**R1 · 实际可达的路径被报成未到达。** 声明 wrap 的头为 Keep(?t)，唯一前提也是 Keep(?t)；另有无前提的 end，头为 Keep(Int)。目标 Keep(Int)，指定 root 选 wrap、root.0 选 end。代入 t=Int 后，有限证据恰为 wrap(end)，两个节点各自有两个匹配头。V1 在读取 root.0 的选择前执行祖先目标检查，求解退出 2 并报 unreached choice: root.0。仅指定 root 时，实际返回的循环节点本身却带 path=root.0。课程读取者会误以为路径拼写不对。建议支持这种有限的显式分支并保留重复分支的中止与预算，或者在模型合同中明确排除并给出准确的路径和阻断原因。验证器应与解决方案一致。

**独立数据。** 新写的两参数 Rel 输入覆盖四行地面目标。双重匹配时，选择 common 可得 common(pB)；选择 rightB 到达缺失的 Paint(B)。三前提 Cook(Box(A),Box(B)) 给出 cook(b,a,b)。五份变更过的证书分别改变前提次序、前提数量、绑定、候选集及子字典，逐一从 replay 命令退出 2。限制三个访问节点时，未展开的前提索引为 2。非地面目标、头外自由变量均返回 2。另跑原生 10 组测试全部通过。

```sh
sha256sum -c evidence/v1-sha256.txt
python3 -B -m unittest -q
python3 -B reviews/v1-cases/check.py
```

[独立脚本](v1-cases/check.py) · [V1 原始结果](v1-cases/observed.json)
