# V3 独立终验

评审人 /root/p14，2026-12-03 UTC。检查批次版本 `a22a19d73fe1390ea43c3dece42fc13641a84584`。在项目根目录执行 `sha256sum -c evidence/v3-sha256.txt`，13 项全部一致；`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` 的 16 项测试全部通过。结论为**通过本次终验**。

V1 报告中三个原命令都以 2 退出，标准输出为空，错误依次指出重复字段 x、T0.rax、model。对五个样例重新用 compare、witness、replay 三个公开命令另行导出和验证了 15 份 TSO 凭据，终帧寄存器等于所选结果，各 FIFO 均清空。以 SB 的 00 为目标运行 `python3 -B litmus.py fences examples/sb.json --pick '{"T0.rax":0,"T1.rax":0}' --limit 31 --json`，三种较小放置均为 unknown，双栅栏在 31 个状态下完成排除，最低数保持 null。state limit 1 的四组均 unknown。提高至 34 后前三组均能反证，双侧栅栏是已证明的最少两个。

## 四线程独立反例族

另造两个互不共用地址的 SB 实例，用四枚寄存器均读到 0 的结果挑战等价最小放置枚举。独立推论是只要完整栅栏挡住任意一整个子实例，四个零就不再可能；每个子实例只挡一侧，仍可分别构造并串联它们的 00 见证。以下生成程序及命令可复现检查。

```sh
python3 - <<'PY'
import json, pathlib
doc = {"memory": dict.fromkeys("xyuv", 0),
       "threads": [[["write",a,1],["read",b,"r"]] for a,b in ("xy","yx","uv","vu")]}
pathlib.Path("/tmp/two-sb.json").write_text(json.dumps(doc))
PY
python3 -B litmus.py fences /tmp/two-sb.json --pick '{"T0.r":0,"T1.r":0,"T2.r":0,"T3.r":0}' --limit 4096 --max-trials 11 --json > /tmp/two-sb-report.json
python3 -B litmus.py replay /tmp/two-sb-report.json --trial 1 --json
```

方案预算 3 时结果未知，6 时能证明最少数 2，但尚未找全等价解。11 时做完基准、四个单侧、六个双侧组合，恰有 T0+T1 和 T2+T3 两组排除目标，其余 9 份反例经 replay --trial 实际重放均得四个零。验证适用范围为 README 所列的有限、直线、等宽读写与完整栅栏模型。
