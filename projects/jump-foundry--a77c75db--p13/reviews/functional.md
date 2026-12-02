# P13 跳距铸字机 · 独立功能评审

评审人 `/root/systems_review`，2026-12-01 UTC。未参与编写或修改项目。被审提交 `c3973ec50962205b376071b85d203577923f3ab5`，初始工作树干净。评审时从 `projects/jump-foundry--a77c75db--p13` 复制到临时目录运行。Linux x86_64、CPython 3.12.14、GNU Binutils 2.44。

**结论：通过。** 源码输入、同步松弛、磁盘字节码、独立解码、执行与错误路径均实际操作。逐指令验证及跨工具比较支持项目对教学指令集的承诺。镜像总长溢出的报错只给上限，见下文。

## 从可运行入口重放

以下命令在项目目录执行，输出目录先用 `d=$(mktemp -d)` 创建。

```sh
export PYTHONDONTWRITEBYTECODE=1
python foundry.py explain examples/cascade.jf > "$d/cascade.txt"
cmp "$d/cascade.txt" evidence/cascade.txt
python foundry.py asm examples/countdown.jf -o "$d/count.jfb"
python foundry.py dis "$d/count.jfb"
python foundry.py run "$d/count.jfb" --trace --limit 100
python foundry.py asm examples/countdown.jf --all-long -o "$d/w.jfb"
python foundry.py run "$d/w.jfb"
python -m unittest -v
python evidence/v0.py > "$d/v0.txt"
cmp "$d/v0.txt" evidence/v0.txt
python experiment.py --check > "$d/experiment.txt"
cmp "$d/experiment.txt" evidence/experiment.txt
python gnu_probe.py > "$d/gnu.txt"
cmp "$d/gnu.txt" evidence/gnu.txt
```

读回的短版 12 字节、长版 14 字节。短版减一指令为 `11 ff`，回边为 `0005 34 fb → 0002`。两版结果均为 `{"acc":0,"output":[4,3,2,1],"steps":15}`。实际级联布局大小为 261、262、263，首目标位置依次 129、130、131。13 项作者测试通过，四份文本对照通过，`experiment.py --check` 重算的 256 行 CSV 与存档相同。作者样本有 10,240 种长短配置，两种编码各与源语义对照 2,699 个执行步骤。GNU 实测五种模拟几何都得到相同宽度决策，向后加宽时两个 ISA 的位移分别为 −130、−132，与手册所列两种长格式的长度差相符。

## 单独构造的字节判据

按文档建立独立操作码表，给 JMP、JZ、JNZ 各建八种前跳和八种后跳，覆盖 +127/+128、−128/−130、+32767/溢出及 −32768/溢出。逐字节比较操作码、位移小端序、填充和停机。对超距跳核验报错中的原始行号。另以种子 8711 生成 250 个各带六条分支、六段填充的交错程序，独自枚举每例 64 种布局，手工构建所有可行镜像中最短者。与正式汇编结果整张镜像比较。没有调用正式解码器或提交的实验预言机计算预期值。

```text
exact i8/i16 bytes and out-of-range diagnostics: 48
65537 -> image exceeds 65536 bytes
250 programs, 16000 assignments; whole-image byte equality, histogram of rounds: {1: 1, 2: 237, 3: 12}
```

`.pad 65535` 后跟一个 HALT 恰好生成 65,536 字节；再加 NOP 则拒绝。README 第 55 行所说的“溢出会报告行号”适用于单跳位移溢出，`assembler.py` 的镜像总长检查只报 `image exceeds 65536 bytes`。这是诊断文字的精度问题，未影响镜像大小或程序执行。

## 需求与技术依据

核阅 2015-04-14 提问正文及回复。提问者实际讨论前向标签定址及多个跳转，回复明确分析因宽度选择而需要迭代，符合此处示例的学习目标。GNU 官方手册说明 8 位短位移不足时选择较长形式，亦记载仅支持短跳的若干指令。自定义 VM 对三个助记符都可加宽，其实验范围已有说明。[当事人提问及回复](https://stackoverflow.com/questions/29631264/x64-calculating-forward-jumps) · [GNU as 手册](https://sourceware.org/binutils/docs/as/i386_002dJumps.html)

复现用字节 SHA-256：短版 `c4047894b0c9c0dd820a46a5eca8cfa3d25d62742b4fd6a8bd31975757396f5a`；长版 `7eb725e242a2e55d9833fbad5d2edf8bbb1f4ef015a58da6e3cfb795911a7671`。下附独立判据。将代码保存为 `review.py`，在项目目录执行 `python -B review.py`（亦可把文件置于临时目录并将项目路径加入 PYTHONPATH）。

<details>
<summary>完整独立复验脚本</summary>

```python
import itertools, json, pathlib, random, subprocess, sys
from collections import Counter
sys.path.insert(0, str(pathlib.Path.cwd()))
from assembler import assemble, SourceError

# Direct byte expectations; no implementation decoder, layout sizes or op tables imported.
ops=[('jmp',48),('jz',50),('jnz',52)]
n=0
for op,base in ops:
    for gap in [1,126,127,128,129,32766,32767,32768]:
        source=f'{op} t\n.pad {gap}\nt: halt'
        if gap>32767:
            try: assemble(source)
            except SourceError as e: assert 'line 1' in str(e)
            else: raise AssertionError('accepted +32768')
        else:
            size=1 if gap<128 else 2
            expected=bytes([base+size-1])+gap.to_bytes(size,'little',signed=True)+bytes(gap)+b'\xff'
            assert assemble(source).code==expected
        n+=1
    for pad in [1,125,126,127,128,32764,32765,32766]:
        source=f't: .pad {pad}\n{op} t\nhalt'
        if pad>=32766:
            try: assemble(source)
            except SourceError as e: assert 'line 2' in str(e)
            else: raise AssertionError('accepted -32769')
        else:
            width=2 if pad<=126 else 3
            d=-(pad+width)
            expected=bytes(pad)+bytes([base+width-2])+d.to_bytes(width-1,'little',signed=True)+b'\xff'
            assert assemble(source).code==expected
        n+=1
print('exact i8/i16 bytes and out-of-range diagnostics:',n)
assert len(assemble('.pad 65535\nhalt').code)==65536
try: assemble('.pad 65535\nnop\nhalt')
except SourceError as exc: print('65537 ->',exc)
else: raise AssertionError('accepted 65537')

rng=random.Random(8711)
observed=Counter()
for n in range(250):
    pads=[rng.choice((1,31,62,63,64,124,125,126,127,128,129)) for j in range(6)]
    tags=[rng.randrange(13) for j in range(6)]
    mnemonics=[rng.choice(ops) for j in range(6)]
    lines=[]
    for j,p in enumerate(pads):
        lines.extend([f'L{j*2}: {mnemonics[j][0]} L{tags[j]}',f'L{2*j+1}: .pad {p}'])
    source='\n'.join(lines+['L12: halt'])
    best=None
    for widths in itertools.product((2,3),repeat=6):
        pc=[0]
        for w,p in zip(widths,pads):
            pc.extend([pc[-1]+w,pc[-1]+w+p])
        disp=[pc[tag]-pc[2*j+1] for j,tag in enumerate(tags)]
        if not all(((-128,127) if w==2 else (-32768,32767))[0]<=d<=((-128,127) if w==2 else (-32768,32767))[1] for d,w in zip(disp,widths)): continue
        binary=bytearray()
        for (name,op),w,d,p in zip(mnemonics,widths,disp,pads):
            binary.extend(bytes([op+w-2])+d.to_bytes(w-1,'little',signed=True)+bytes(p))
        binary.append(255)
        if best is None or len(binary)<len(best): best=binary
    actual=assemble(source)
    assert actual.code==best
    observed[len(actual.rounds)]+=1
print('250 programs, 16000 assignments; whole-image byte equality, histogram of rounds:',dict(sorted(observed.items())))
```

</details>
