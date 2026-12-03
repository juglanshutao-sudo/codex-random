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
