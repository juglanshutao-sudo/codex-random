# R03 贷项更正的独立复核

2026-12-04 UTC，独立复核代理 `/root/p12r1_audit`在 Linux 上验证了候选提交 `dc803ad1fb2dfe6f3de5623c5edf2e84b176709b`，P12 子树为 `edae457a96694dfa756d461b48aae739abbb1600`。基线是 `2cb25abb990d5c673b575d37a2c48078cc350a00`，P12 子树为 `c409d6d03e994c2dd8d67d9f996b17962a6636b5`。测试只读检出目录，在新建的临时目录中创建并检查输出。

| 检查 | 实际观测 |
|---|---|
| 从原件更正并重开 | 通过三个独立 CLI 进程解码、编码再解码。按凭证复算 125 × 1.50 − 0.05 = 187.45，CSV 仅改 R03 的 amount。四个重开金额依次为 37.80、−0.00、−187.45、31.17，合计 −118.48，件数合计 152。 |
| 修改边界与保留字节 | 以四行手写原始字节为输入预期，再将绝对区间 [27,30) 替换为 `18 74 5B` 构造独立的 48 字节完整预期。编码结果与预期逐字节相等。只有偏移 27 的 17→18 和 28 的 84→74 改变。偏移 29 保留 B 负号，金额符号依次仍为 A、D、B、E，件数均为 F。 |
| 差异报告的独立对照 | 原件与自身比较退出 0，更正件与原件比较退出 1，输出的每一行均符合预期。另以更正件为起点，在 48 个绝对位置各生成一个合法单字节变体。以标准库按记录位置切片、从十进制半字节独立解读数值，逐行核对全部输出。24 个字段字节和 24 个未声明字节均准确定位并归类。四种只换符号、数值相同的变体 A→C、D→B（负零）、B→D、E→F 均可见。 |
| 拒绝残损候选 | 分别去掉最后一个字节、追加一个字节、去掉最后一条完整记录、更换末条金额的符号为非法 0。四次均退出 2，标准输出为空。非法符号诊断明确指出第 4 条、amount、偏移 41 的低半字节。 |
| 失败时保留已有输出 | 在独立 CSV 中先把 R01 金额改成合法的 11.11，再把 R04 的 units 改成溢出的 10000。将上次成功生成的 48 字节文件作为输出，编码退出 2，报告第 4 条 units 超出精度 4。完整输出与失败写入前保存的更正件逐字节一致，目录中无编码器临时文件残留。原始样本也逐字节如初。 |
| 回归 | `python3 -B -m unittest -v` 运行 17 项，全部通过。案例脚本在临时父目录的全新子目录重放成功，三个正向 CLI 退出 0，另一次第 4 条 amount 精度错误退出 2。 |

原件 SHA-256 为 `6aefaea02aecda281013ec7c341adfa9094e347a9f73cd3f0496fdb6b4508639`。更正件为 `234f1ec7585c644951cb57945ab13c90a7abbaaa8f1492725a5b8b2293293da3`。本轮复核的业务输入是仓库四笔模拟凭证；未重跑历史的 AWS 对照。

在 P12 项目根目录可独立核对整个目标文件，并重放公开 CLI：

```sh
python3 -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, sys
case = Path('examples/correction-r1')
before = (case / 'before.bin').read_bytes()
after = (case / 'after.bin').read_bytes()
assert len(before) == len(after) == 48
assert before[27:30] == bytes.fromhex('17845B')
assert after == before[:27] + bytes.fromhex('18745B') + before[30:]
with TemporaryDirectory() as parent:
    subprocess.run([sys.executable, '-B', str(case / 'replay.py'),
                    str(Path(parent) / 'fresh')], check=True)
PY
```
