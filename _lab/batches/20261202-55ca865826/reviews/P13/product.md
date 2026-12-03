# 双向帧谱 · V1 独立产品实测

评审人为 /root/systems_review，未参与实现。Linux、CPython 3.12.14，仅标准库。由提交 edb7def66a69c3c494aaa76c401423ae1ab47ce3 解析出项目树 dc49055b13b49842e5b505c7828faa4b2454d9d9，按该树离线解包到独立临时目录。已阅读 README、schema.py、wire_runtime.py、duet.py、真实样本声明及格式。

## 从设备文件到编辑重开

- 运行教程的 compile、inspect --chunk 1、tools/replay.py、tools/verify.py 及指纹检查。生成模块单独放到 /tmp，按真实导入接口反复读同一份 24 字节 pocket.score，在每个位置切为两块并插入一个空块。25 个切点均返回相同对象和区间 [(0,7),(7,22),(22,24)]，逐帧 encode 拼接均等于原文件。
- 编辑轨名和一枚音符后重新打开输出，title 为 43656c65737461、count 为 2，三个 vendor 仍为 e7、a5、80。将全部有效字节再加 ff 同块交给库，WireError.completed 含 3 帧，unknown-tag 位于 $.body、偏移 25。删去原文件最后一个字节，finish 输出 truncated、$.vendor、偏移 23、缺 1 字节。
- 以 7 字节分块打开 304 字节的真实 presets.phdr，从 CLI 导出八条可编辑对象。另用标准库 struct 的 <20sHHHIII 逐条逐项读取并核对；首条是 Flute TB、预置 73，末条是 Room、bank 128。encode 后实际文件字节完全相同。

## 需要修订的见证

旧格式仅有一个 u16le，字段名 sample。新格式同名字段为 u8。运行 compare old.json new.json --alphabet 00 --max-bytes 2。按长度只有空串、00、0000 三个候选。第三个是正确的最短见证。旧版报告 $.sample [0,2)；新版仅给出 {"code":"frame-count","count":2,"path":"$","offset":1}。新版实际把同一输入解成 [0,1)、[1,2) 两个字段，导出报告无法查阅这两条轨迹。duet.py 的 exactly_one 在数量错误时只取计数，捕获解析异常时也只取 diagnostic，忽略了该调用此前已完成的帧。

验收时用这两个单字段声明核对见证两侧的帧、字段和分界；再用旧版固定两字节、新版一字节标签可成功或失败的声明构造“完成前缀、再出错”，检查完成轨迹与损坏帧偏移都能随报告重开。修订应保留 tested、最短性与预算耗尽状态。核心编解码链在以上独立实测中通过，缺口集中在比较报告。

Kaitai 的编辑与重写工作流在样本上能完成，Construct 的同定义双向要求由原字节回读支持。EverParse 的证明强度超出本项目，现有证据是有限测试。本次以官方指南定位需求，以 struct 和实际文件作可执行参照，未运行这三个外部工具。
