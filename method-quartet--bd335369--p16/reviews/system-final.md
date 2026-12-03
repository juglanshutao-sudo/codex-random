# P16 独立系统终验

2026-12-03，评审人 `/root/system_audit`。产品版本 V3，批次 `20261202-bd335369`，冻结提交 `0466d197d9367e1cf9f3448a8fadcba36fda568f`。评审人负责独立 V1 与本次终验，未参与产品研发。环境为 Linux、CPython 3.12.14；以下命令从对应项目的隔离导出目录运行。

```sh
review_dir=$(mktemp -d)
git -C /workspace/random-lab archive 0466d197d9367e1cf9f3448a8fadcba36fda568f:method-quartet--bd335369--p16 | tar -x -C "$review_dir"
cd "$review_dir"
```

**判定：通过。** 回放能定位 V1 的真假值失配；原生 SBCL 的八个独立实现用例与 Python 在值、错误类别和记录标记顺序上全部吻合。新对照命令还能指出各方法组最早发生变化的位置。[V1 反例与操作](system-v1.md)

### 正式入口复验

- 把原归档 `report.events[0].depth` 从整数 0 改为布尔 false，运行 `python3 -B quartet.py replay bad.json --json`。退出 2，结构化差异的路径为 `report.events[0].depth`，记录值明确为 false、重算为 0，两侧均 present=true。追加和缺少字段、错误归档重放另有测试覆盖。
- 沿用 V1 自拟的 x、y、z 三轴交叉特化声明。每种排列执行 `python3 -B quartet.py compare spec.json --order x z y --json`（替换顺序），再以普通 `run --order` 核对实际进入的方法。六项结果都与手算包装串一致。原 xyz 与新 xzy 比较，before/primary 首差在第 2 位，after 在第 1 位；原 xyz 与新 yxz 比较，before/primary 在第 1 位，after 在第 2 位。同序对照报告无差异。
- `python3 -B quartet.py compare examples/exhibition.json --args Vessel Medium --order medium object --json` 返回对照成功，两侧仍各自标明 `no-next-method`。三轴中把优先序写成 x x z，则直接返回 2 和 `precedence-order`。
- 实际启动下列原生运行时，也另以该二进制直接执行 `tests/native-quartet.lisp`，核对未经过 Python 的标准输出。现场版本为 SBCL 2.5.2.debian。xy-cross 返回 `<[A(B)]>`、10 个标记，yx-cross 返回 `<[B]>`、9 个；around 截断仅有 1 个，主方法链底错误前保留 3 个。有辅助方法而无主方法、只有截断 around 和完全无适用方法三个用例都没有记录标记，错误类别与各自的模型结果相符。

```sh
python3 -B tests/check_native.py --sbcl /tmp/p16-sbcl-2.5.2/usr/bin/sbcl \
  --core /tmp/p16-sbcl-2.5.2/usr/lib/sbcl/sbcl.core
python3 -B tests/v0_probe.py
python3 -B -m unittest discover -s tests -v
```

原生对照输出 `8 cases matched`；Python 套件 14 项通过。在此临时目录之外，可用本机的 `--sbcl sbcl` 运行同一份原生夹具。按首个不同参数决定优先级以及 before、after、around 组合语义，与 Common Lisp HyperSpec 的相应规定核对。[实参优先序](https://www.lispworks.com/documentation/HyperSpec/Body/07_ffab.htm) · [标准方法组合](https://www.lispworks.com/documentation/HyperSpec/Body/07_ffb.htm)

### 残余范围

原生对照直接检验八个用例的外部值、错误类别及方法体记录顺序。进入、返回、next 和深度等模型事件由独立预期与 Python 测试校验。覆盖范围限于文档声明的单继承、原实参 next、单字符串结果等子集。
