# P07 独立评审 D

评审人 /root/review_d。被审版本 7cab5bafa39a0443af54bc96d6bd5c41075d803e，项目源码和样例与 cfa50ac2b7665fd635ee4c14fa4ee4ebab7f3277 相同。固定版本导出到临时目录后实测。环境为 Linux x86_64、Python 3.12.14、GNU objcopy 2.44。

## 实际操作与读回

从项目目录运行，以下产物写入新建的临时目录，下例用相对文件名表示。

```sh
python -B -m unittest -v
python mosaic.py merge examples/lower.s19 examples/upper.s28 -o out.s28 --report merge.json
python mosaic.py audit out.s28 --report reopened.json
objcopy -I srec -O binary out.s28 bytes.bin
python mosaic.py merge examples/lower.s19 examples/disagree.s19 -o out.s28
objcopy -O srec -j .rodata --srec-forceS3 /usr/bin/true true.s37
python mosaic.py merge true.s37 -o true-merged.s19 --report true-merge.json
objcopy -O binary -j .rodata /usr/bin/true reference.bin
objcopy -I srec -O binary true-merged.s19 roundtrip.bin
cmp reference.bin roundtrip.bin
```

六项测试全部通过。合并文件 SHA-256 为 `42142fb57e5a9a1f5d1358f08ac29c4e944bf8a4c1a15f3768a9d30efe470f4c`。重开报告有 3 字节，区间 [65534,65537)，入口 4096。GNU 转回二进制为 `12 34 ab`。带冲突合并退出 2，地址 65535 的两个候选值 52 和 171 各自保留来源首行，旧产物逐字节相同。

另取本机真实 ELF 的只读数据，由 GNU 强制导出 S3，独立对照原 ELF 直接抽取结果。两个 2,895 字节的文件完全相同，SHA-256 均为 `0d53abf5df2cc0c016393dbd8d5b4dcb2e936bcdf78a518071b51a3aeefb31d6`。

## 需求与实现

阅读 mosaic.py 中 parse_record、read_source、inspect、render、main 与配套样例。按地址累计全部值和文件行号，按实际占用连续区间输出，符合 README 从 SRecord 合并诊断、GNU objcopy、hexrec 提取的需求。本次独立交叉操作实际调用 GNU objcopy，其余两项为说明书的能力对照。

## V1 待修正

`python mosaic.py audit examples/lower.s19 examples/upper.s28 --width 16` 返回 0，报告 mergeable 为 true。相同参数改成 `merge` 并给新输出路径，返回 1，错误为 `requested width cannot represent address 0x10000`。预检接受该参数却跳过 render 内的宽度验证，会让依赖退出状态的交接流程误判。建议 audit 与 merge 共用宽度检查，并用能容纳地址的 24 位和不能容纳地址的 16 位各做验证。V1 等待修正后独立复验。
