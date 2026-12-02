# P16 失位字 · 独立终审通过

评审者 `/root/check_d` 未参与实现。在 Linux / Python 3.12.14 的独立临时目录复验提交 `61afe625692af72ea6b0cd543125c3253c0c5e91`。

```sh
python -B -m unittest -v
python -B oracle.py > oracle-out
cmp oracle-out evidence/v0.txt
python -B vt.py encode 7 2 3
python -B vt.py rank 7 2 0011110
python -B vt.py decode 7 2 001110 > mine.json
python -B vt.py decode 7 3 001110 > other.json
python -B vt.py verify mine.json --expect 7 2 001110
python -B vt.py verify other.json
python -B vt.py verify other.json --expect 7 2 001110
```

**初审 C 建议的信道输入绑定已闭环。** 类 2 的证书通过，恢复原字 0011110，可行删除位置 3 到 6，原字的枚举序号为 3。相同残字在类 3 下也有内部自洽的证书，通过裸 verify；将它交给已知码类为 2 的接收者，用 --expect 复核时返回 2 并指出输入不匹配。

**V3 类大小已作独立数值核对。** 下列命令均实际运行。小规模 n≤11 的逐位删除 oracle 输出与已交付证据逐字节相等。另以长度 128 向前累计余数（初始余数 0 计 1，每个位置将原计数和旋转该位后的计数相加），其第 1 类与 CLI 的 37 位整数相等。n=8191 时模数为 2¹³，第 777 类与精确的 2⁸¹⁷⁸ 相等。n=10000、a=7 返回 3007 位整数，十进制 ASCII 的 SHA-256 为 `08e9ea57a9e84f5c9bac2def25408b729350bfd690409dc3e346505be5613297`，与 V3 记录一致。10001 的请求返回 2 并提供上限。

```sh
python -B vt.py size 128 1
python -B vt.py size 8191 777
python -B vt.py size 10000 7
python -B vt.py size 10001 1
```

7/7 测试通过，含各余数的级数对照、所有小字的物理删除位置、证书改写、序号往返和 256 位边界。README 定位到 Sloane 综述、VT_codes 及 Error Correction Zoo，说明本项目的输入为二元字、可信码类及单删；这些假设影响证书可证明的结论。[初审](C.md) · [枚举 oracle](../oracle.py) · [V3 数值证据](../evidence/v3.txt)
