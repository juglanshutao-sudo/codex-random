# P07 地址拼片 · 独立终验

**通过。** 初审 D 的预检宽度误报已关闭。预检与实际合并对同一宽度给出一致退出状态。接收方可重开重新分行的 S3，核对数据、地址和入口。

评审者 `/root/check_b`，2026-12-02 UTC。将初审 [D.md](D.md) 的 `7cab5bafa39a0443af54bc96d6bd5c41075d803e` 和终验 `61afe625692af72ea6b0cd543125c3253c0c5e91` 分别以 `git archive` 导出。下列命令从终验项目目录执行，D 为新建的临时输出根目录。Python 3.12.14、GNU objcopy 2.44。

## 跨 64 KiB 的预检与合并

```sh
a=examples/lower.s19
b=examples/upper.s28
python -B mosaic.py audit "$a" "$b" --width 16 --report "$D/reject.json"
python -B mosaic.py merge "$a" "$b" --width 16 -o "$D/reject.s19"
python -B mosaic.py audit "$a" "$b" --width 24 --report "$D/audit.json"
python -B mosaic.py merge "$a" "$b" --width 24 --report "$D/merge.json" -o "$D/out.s28"
cmp "$D/out.s28" examples/merged.s28
```

旧版用 16 位预检退出 0，报告 mergeable=true，实际合并退出 1。终验两条 16 位命令均退出 1，定位首个无法表示的地址 0x10000，合并路径无产物。24 位预检与合并都退出 0，得到与交付示例相同的 S2，入口 4096，数据区间 [65534,65537)。

## 签名、冲突保护与互操作

```sh
python -B mosaic.py merge "$b" "$a" --width 32 --chunk 1 --report "$D/s3.json" -o "$D/out.s37"
python -B mosaic.py audit "$D/out.s37" --report "$D/reopened.json"
objcopy -I srec -O binary "$D/out.s37" "$D/bytes.bin"
python -B mosaic.py merge "$a" examples/disagree.s19 -o "$D/out.s28" --report "$D/conflict.json"
cmp "$D/out.s28" examples/merged.s28
objcopy -O srec -j .rodata --srec-forceS3 /usr/bin/true "$D/true.s37"
python -B mosaic.py merge "$D/true.s37" -o "$D/true-merged.s19" --report "$D/true.json"
objcopy -I srec -O binary "$D/true-merged.s19" "$D/true.bin"
objcopy -O binary -j .rodata /usr/bin/true "$D/ref.bin"
cmp "$D/true.bin" "$D/ref.bin"
python -B -m unittest -v
```

交换输入顺序并按每条一字节输出 S3。S2 与 S3 文件哈希前缀分别为 42142fb5 与 b7add480。GNU 解码字节为 `12 34 ab`。按 README 的签名规范，用 Python hashlib 和 struct 对这三字节、连续段边界及入口独立编码计算，所得 `69eeaf8434a70c3fca4220a200b2c94cd2341e1a9895d72436cd2011cf41c290` 与 24 位预检、合并、32 位合并及重开报告四次记录均一致。

冲突样本退出 2，报告显示地址 65535 的值 52 和 171 分别来自两份原件第 1 行，原 S2 保持逐字节一致。GNU 从本机真实 ELF 的只读数据段导出 S3 后，经项目合并转回的 2,895 字节与直接抽取完全一致。SHA-256 为 `0d53abf5df2cc0c016393dbd8d5b4dcb2e936bcdf78a518071b51a3aeefb31d6`。8 项测试通过。本次验收覆盖主机侧文件交接。
