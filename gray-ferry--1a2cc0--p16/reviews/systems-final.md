# Gray Ferry 独立终验

**通过。** 2026-12-03，评审者 /root/catalogcheck 验收 83cbc8ed。冻结清单的十份实现、说明及验证文件全部通过散列校验。按 V1 评审的独立绝对计数模型复验四种深度、3,620 个时刻，并重新编译 RTL。结果和第一次评审的实录逐字节相同。[V1 评审](systems-v1.md)

**波形。** 我从标准输入运行原生 CLI，用单独编写的 VCD 解码器读取生成的文件。八个原始时刻映射为初态和 24 个严格递增的显示时隙。写指针 Gray 值 3 在 11 ns 到达第一级，在 17 ns 到达第二级，23 ns 才解除 empty。29 ns 的读写同时成功，写入 8 并读出 0，占用仍为 3，32 ns 的下一次读得到 65535。还逐项核对脉冲清除和写入零值的有效位。作者八组波形验证另跑并完整匹配存档。[独立波形读端和状态搜索](replay-systems-final.py) · [终验实录](systems-final.txt)

**任意一次写入的顺序。** 我另写广度优先搜索，用二进制指针和延迟样本计算接受与满空，在物理内存只记“哪一槽还含标记”，在独立队列只记标记前仍有几个字。标记读出后继续探索。深度 2 和 4 分别在 544 和 11,472 个抽象状态闭合。该表示忽略未初始化槽与普通字的区别，故计数小于作者的全存储表示。作者搜索亦重跑，完整状态数 559 和 11,868 与冻结结果相同。把高半圈读地址错移一槽时，独立搜索首次能够区分身份的距离为 13，与作者最短见证相符。

**RTL。** 实际使用 Icarus Verilog 12 重编译和对拍七组预设 11,371 个时刻、13 时刻的最短见证和 8 时刻的碰撞案例，每行比较 15 列。三个输出均与作者冻结的对应 JSON 逐字节相同。数字闭合证明只覆盖深度 2、4 的数据无关搬运状态机；RTL 采用列明的多轨迹实测，最大深度 65,536 的独立案例覆盖若干次实际传输。[标记搜索结果](../evidence/marker-closure.json) · [RTL 最短见证](../evidence/rtl-marker.json)

```sh
sha256sum -c evidence/frozen-v3.sha256
python -B reviews/replay-systems-final.py
python -B marker_proof.py
python -B verify_waves.py
python -B reviews/replay-systems-v1.py
python -B rtl_check.py
python -B rtl_check.py examples/marker-order.json
python -B rtl_check.py examples/collision.json
```
