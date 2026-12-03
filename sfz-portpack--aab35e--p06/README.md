# SFZ Portpack · SFZ 乐器交付包

已有的 SFZ 乐器可以散放在映射、采样和备用录音目录里。Portpack 从指定入口追踪字面量引用，将映射及所需采样原样收入一个 ZIP。收件人解压后从清单的入口打开乐器。Python 3.8+，只用标准库。

## 从示例开始

在本项目目录运行。三个命令分别列出依赖、生成交付件、以临时新目录重开交付件。

```sh
python3 sfzpack.py scan examples/library Keys/Studio.sfz
python3 sfzpack.py pack examples/library Keys/Studio.sfz studio.zip
python3 sfzpack.py check studio.zip
```

预期清单有三个 SFZ 和两份 WAV。示例中，入口两次包含同一分发映射，后者再包含区域映射。Felt 和 Bright 两层各自引用所在目录里的 Warm Note.wav。同一个采样被两个 region 使用，ZIP 各收一份。内置正弦波不需要素材文件，Unused Tone.wav 会被略过。附带的三份 WAV 是为本示例合成的单声道短音。

将示例路径换成实际素材根和相对于根的入口即可。入口可以在子目录，目标 ZIP 的上级目录须已存在，输出使用新文件名。失败返回非零退出码，映射错误含素材根内的文件名和行号。扫描结果也可单独保存。

```sh
python3 sfzpack.py scan examples/library Keys/Studio.sfz > studio-manifest.json
python3 verify.py
```

## ZIP 内容和重开

manifest.json 含入口、引用所需的目录、每个文件的相对路径、角色、字节数及 SHA-256。references 将源文件和行号对应到解析出的 include、sample 或内置波形。同一位置在不同上下文可能对应多条记录。library/ 保留原文件结构与内容，解压示例后入口为 library/Keys/Studio.sfz。

pack 在临时目录建立 ZIP，并运行与 check 相同的验证流程后才写出新文件。check 拒绝重复或危险的归档成员，把映射与采样解到新建的临时目录，从入口再遍历一次，逐项比较依赖、内容哈希和源行引用。哈希可发现清单与内容之间的不一致。交付未附带签名。

## 本版使用的路径规则

- 所有 SFZ 映射均为 UTF-8（可带 BOM）。每条预处理指令独占一行，只支持带双引号的字面量 #include。嵌套 include 也从入口所在目录出发。
- sample 默认从入口目录出发。default_path 相对入口目录，可带或省略末尾斜杠，显式空值重置为入口目录。include 如同文本内联，继承先前的 default_path，并将内部变更带回调用方。遇到新的 control 标头会保留当前前缀。目录必须存在。
- 一个 opcode 的值在同一行读取，止于下个标头、由空白引出的下一项 opcode、注释或行尾。支持未加引号的空格名，也支持双引号包住的完整路径。文件名本身含空格和类似 key=60 的片段时请加双引号。支持 // 与跨行 /* … */ 注释。
- 接受两种斜杠和根内的 ..，逐段核对大小写，按 Unicode NFC 和大小写折叠检测同名冲突。错误保留各路径的原拼写与源行，附转义拼写以区分组合重音。单个带重音文件按映射使用的拼写入包。拒绝同一目录下与引用名大小写折叠相同的多个名字、符号链接、盘符、绝对路径、越出根目录和 Windows 保留文件名。条件预处理、变量、宏以及动态路径不在当前范围。include 最深 200 层。
- 支持 *silence、*sine、*triangle、*saw、*square、*noise。其他以星号开头的名字会报告源行。遍历只追踪 include、default_path 和 sample，适用范围为仅依赖这些文件引用的乐器。具体播放器的扩展 opcode 或波形支持情况需另行确认。

SFZ 格式参考：[模块化乐器](https://sfzformat.com/tutorials/modular_instruments/) · [sample opcode](https://sfzformat.com/opcodes/sample/)

## 收件人交接与采样恢复

在收件盘上选择一个尚未存在的目录。unpack 直接写入该目录，在该卷重新遍历并校验 SHA-256，成功后打印入口路径。示例中可在采样器里打开输出的 Received/Keys/Studio.sfz。

```sh
python sfzpack.py unpack studio.zip Received
python sfzpack.py locate studio.zip "Warm Note.wav"
```

示例里第二条命令会列出两个同名录音，包含各自的完整相对路径、SHA-256，以及使用它的 SFZ 行号。若后续扫描发现某个录音缺失，按 locate 返回的完整路径恢复，再重扫整个乐器。

```sh
python sfzpack.py restore studio.zip Received "Media/Felt/Warm Note.wav"
python sfzpack.py scan Received Keys/Studio.sfz
```

restore 校验交付包和接收端原始映射，只写回指定的缺失文件。该文件的父目录须仍存在。修复多个目录或重开的版本已修改映射时，可用 unpack 将原始交付件解入另一个新目录进行比对。

## 固定 sfizz 乐器的两机验收

从项目目录运行。发送端取回固定版本 MeatBassPizz 的映射和四个 round-robin WAV，逐个比对上游 Git blob ID。接收端无需联网。将同一个 ZIP 复制到另一台机器，可按两端日志里的归档 SHA-256 核对传输件。

```sh
# 发送端，文件名须未占用
python verify_sfizz.py --send meatbass.zip

# 接收端，在实际接收卷上使用临时目录
python verify.py
python verify_sfizz.py --receive meatbass.zip
```

按系统设置 TMPDIR（Unix）或 TEMP/TMP（Windows）可选定收件测试卷。接收探针输出该卷实测的 NFC/NFD 和大小写等价性，在新路径解开乐器，对照全部上游对象，定位并恢复故意从临时库中删去的第三份录音。若仅有一台机器，可运行 `python verify_sfizz.py` 完成单机往返。已有上游样例目录时，可用 `--source 路径` 离线构建。第三方音源不随源码分发。

独立评审以及本项目的固定用例检查路径、映射行和录音字节。本项目内的探针不启动播放器。操作系统和卷语义以对应运行日志为准，Linux 上的运行不能证明 macOS 或 Windows 的实际结果。[sfizz 固定输入](https://github.com/sfztools/sfizz/tree/f5c6e29f23b8057867c08e88f5f6ac6738baa30b/tests/TestFiles/SpecificBugs/MeatBassPizz)

Linux 发送的同一个乐器 ZIP 已在 macOS 15 和 Windows 2025 上实际重开，两端恢复第三个采样后均通过全库存校验。两端与发送方记录了相同 SHA-256。[三系统日志](../_lab/batches/20261202-aab35e60dc/runs/instrument-transfer.md)
