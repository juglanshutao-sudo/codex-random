# P13 · 产品岗位独立终验

评审人为 /root/systems_review，与初验同岗，未参与实现。核对提交 23cc970379122778bc1ab7fa1e594c5e3832a24e 中项目树 a1bcf02c8ed77532cac7f2de64104afc88e19246，只解包该树，在独立临时目录用 Linux、CPython 3.12.14 与标准库复验。

**终验结论：支持在有界顺序二进制记录的声明范围内验收。** 原见证轨迹缺失已闭合。

## 独立操作与观测

- 重新运行 compare，将旧 u16le 与新 u8 在字母表 00、最长 2 字节下比较。第 3 个候选 0000 的旧侧有一条 [0,2) 帧，新侧有 [0,1)、[1,2) 两条含 $.sample 字段跨度的帧，frame-count 的偏移为 1。把预算降至 2，仍报告 incomplete，next_hex=0000，退出 2。
- 用两个新声明检查另一条见证 0001。两者均保留完整心跳 [0,1) 和坏帧的 $.kind [1,2)。一个诊断 $.body.sample 在偏移 2 缺 2 字节，另一个诊断 $.body 的未知标签 1。已完成帧与未完成帧的诊断能保存在同一份可重开报告中。
- 以两个独立进程和系统管道实测 JSONL 即时读取。在写端保持打开、--chunk 200 时仅送入两个字节 00af，首帧立即可读。再一次送入 00feff，stdout 保留 [2,4) 的第二个心跳后，stderr 报偏移 5 的 unknown-tag，退出 1。
- 真实 SoundFont 数据按 5 字节切分，八条 38 字节对象与独立 struct 布局 <20sHHHIII 的各字段相同。逐行编码生成的 304 字节文件与原件一致，按 1 字节重开得相同八行。另在末尾追加非法第九行，退出 1，原目标内容完全保留，目录中没有残余临时文件。

重跑 python tools/verify.py、python tools/verify_witness.py、python tools/verify_stream.py 及 V3 指纹清单。独立进程内 32,768 条两字节心跳的整组 JSON 和 JSONL 峰值分别为 169,728 和 11,280 KiB；512 条时分别是 13,568 和 11,280 KiB。该结果受 Linux /proc、解释器与输入长度影响。与 Kaitai、Construct 的顺序编辑/构建参照相符；有限枚举仅处理声明字母表内的单帧可读性，字段语义等价和形式证明仍超出覆盖。未发现需阻止当前范围验收的问题。

在该版本的项目根目录运行 python /绝对路径/product-final/recheck.py 即可重做本岗位自编案例。[独立复验脚本](product-final/recheck.py) · [本次实测的原始输出](product-final/observed.json)
