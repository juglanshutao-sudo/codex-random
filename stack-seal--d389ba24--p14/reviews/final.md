# P14 栈合同与推断轨迹 · 独立终审通过

评审者 `/root/check_d` 未参与实现，冻结提交 `61afe625692af72ea6b0cd543125c3253c0c5e91`。在导出的临时项目目录、Linux / Python 3.12.14 实测。

```sh
python -B -m unittest -v
python -B - <<'PY'
from pathlib import Path
for n in (1000,5000):
    Path(f'flat{n}.seal').write_text('1 '*n+'drop '*n+'42')
PY
python -B seal.py run flat1000.seal
python -B seal.py run flat5000.seal
python -B seal.py trace examples/choose.seal > trace.json
cmp trace.json evidence/choose-trace.json
python -B seal.py run examples/choose.seal
python -B seal.py check examples/rejected.seal
```

**初审 B 的平坦栈深度故障已闭环。** 初审的 2001 步程序和独立扩展到 10001 步的程序均在默认预算内退出 0 并打印 [42]。极深的条件语法嵌套仍有已披露的解析器深度限制。

**V3 轨迹可以重开定位。** 用 JSON 读出 steps。第 2 行第 10 列 if 记录合流签名，两个分支分别含 body/then、body/else 下的操作。第 3 行第 12 列 choose 取两个 Int 与 Bool，得到 Int。第 4 行第 17 列的同名调用从两个 Bool 中选一，保留之前的 Int。入口输出 [13, true]。拒绝示例在 2:3 以 2 退出，输出包含 then 和 else 退出栈形 ρ t1 t1 与 ρ。新生成的轨迹与分发 JSON 逐字节相同。

10/10 测试通过，涵盖多态实例化、具体栈上的独立枚举、输入类型与预算。README 给出可定位的 Factor、Gforth、WebAssembly 参照和本语言的范围。例程、签名与冲突诊断均可由本地标准库重建。[初审](B.md) · [轨迹](../evidence/choose-trace.json) · [示例](../examples/choose.seal)
