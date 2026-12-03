# P14 折在哪里 · 产品终验

独立评审 /root/systems_review。冻结提交 `1faa0bdfa05c0ae3716a6c4d58d0a1feda1686da`，Linux x86_64、CPython 3.12.14。按照该提交的路径、树与 blob 哈希复制到全新临时目录，所有复现均在该副本的项目目录执行。评审未修改实现、演示和测试。

## 转折表与导出

`python -B doclayout.py examples/closing-suffix.json -w 1..8 -f table` 的转折段实测为：

```text
6 -> 7  args  break -> flat  [adjacent]
     6 | overflow / suffix / close @ column 7 (offset 0)
     7 | end @ column 8
```

换成 `-w 1,7`，显示 `1 -> 7 ... [sampled interval]` 且宽 1 的见证指向 left。以 `-f json` 导出时前次宽度与见证可同时读取。复查父组使子组从 flat 变 flat* 时当前见证为 null，硬换行保持 break。不存在的 `-g absent` 仍退出 2 并指出组名。初审的输出缺口已关闭。

## 语义、计时与参考界限

- `python -B tests/verify.py`、`python -B tests/revision.py` 返回 0，输出分别与 evidence/v1.json、evidence/v2.json 逐字节一致。穷举/随机共 6,096 次宽度比较；三套实例多宽度的文本、选择位置及回读结果通过。
- `python -B tests/performance.py` 返回 0。旧栈扫描与预索引的 1,760 次完整见证比较摘要为 `e5e998d4d4d789b104769d3a4f3021102a4d0792ae68900f53f2b72aff532074`。64/128 组反复探测同一后缀时旧扫描读取 2,080/8,256 个原子。1,024 组、宽 1,023 的三次中位数为旧扫描 180.7833 ms，建好索引后 1.3390 ms，含建索引 1.8815 ms。宽 1,024 得 188.8654、1.3528、1.9964 ms。小输入冷启动的 500 次渲染旧版 2.8407 ms、建索引版 5.8067 ms，复现了小文档索引成本。
- 真实 print(json.dumps(...)) 的 3 个合法布局被独立枚举。宽 49 的本地选择代价为 (越界 0，3 行)，可选的一行布局越界 5 列；宽 54 可无越界排成 1 行。由此可分别核查 Wadler 的首行选择、嵌套块缩进、与代价型打印器的比较。它不构成所有文档的全局代价最优证明。

产品支持可打印 ASCII，计时来自刻意重叠的后缀、小控制例和一个真实调用。生产代码库常见吞吐未测。本次产品终验通过。
