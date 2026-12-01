# WheelMap · 安装前的 wheel 文件清单

给 WheelMap 一组准备装进同一 POSIX 环境的本地 wheel。它会验证每包 RECORD 中的摘要与大小，把归档成员换算成目标前缀中的路径，并列出每个冲突的来源。它只读 ZIP，运行时无需联网、安装依赖或导入包。

## 在样例中找出冲突

需要 Python 3.9+，已在 Linux CPython 3.12 验证。进入本目录运行：

```sh
python3 examples/make_wheels.py sample
python3 wheelmap.py --python 3.12 sample/atlas-*.whl
python3 wheelmap.py --python 3.12 sample/*.whl
```

第一份报告应显示 atlas 的 4 个摘要文件通过，另一个文件是 RECORD 自身。第二份应显示 atlas 与 beacon 在 `shared/units.txt` 写入不同内容，在 `shared/license.txt` 写入相同内容。drift 独立触发一项哈希错误，报告给出期望和实际摘要。对相同内容的双重归属也应检查，卸载任意所有者可能影响另一方。

```sh
python3 wheelmap.py --python 3.12 --inventory --format json sample/*.whl > audit.json
python3 -c 'import json; r=json.load(open("audit.json")); print([(c["kind"], c["destination"]) for c in r["conflicts"]])'
```

退出码 0 表示在选定范围内通过，1 表示至少一个构件无效、无法读取或出现目标冲突，2 表示命令行用法错误。JSON 会保留有效的兄弟输入和失败构件各自的状态；出现输入错误时，冲突集合可能不完整。单个 wheel 的 `verified` 仅计数有合格 RECORD 哈希且大小相符的文件。每个 wheel 带整个归档的 SHA-256；每个归属带原 wheel、成员、scheme、目标、大小和按实际字节计算的 SHA-256。由入口声明派生的启动器会有 group、command 与 target，生成字节取决于安装器，故 size 和 sha256 为 null。文件摘要不能证明发布者身份。JSON 可重定向保存，普通文本适合本地对照。

## 目标路径如何解释

默认将 purelib 与 platlib 映射到 `lib/pythonX.Y/site-packages`、scripts 映射到 `bin`、data 映射到前缀根目录，headers 映射到 `include/pythonX.Y/<METADATA Name>`。所有路径都相对一个虚拟前缀，区分大小写。X.Y 默认取运行解释器，建议在 CI 中显式指定。可用 `--split-platlib` 将 platlib 单独放到 `lib64`。根目录的纯包标志从 WHEEL 读取。即使 archive 路径不同，.data/data/bin 与 .data/scripts 的同名文件也能匹配。命令行的输入应是同一环境实际要选用的构件，整套跨平台候选集会包含互斥的选择。

遇到文件又被其他成员当作父目录时显示 `file-directory`。对于 entry_points.txt 的 console_scripts 和 gui_scripts，按 POSIX 将命令名投到 bin 目录；与其他启动器或归档文件同名显示 `launcher-overlap`。普通插件组不产生启动器。

核验范围为 Wheel-Version 1.0 中普通归档成员的静态字节与 RECORD、历史签名豁免以及上述模型内的目标。只读真正的文件内容并按 256 KiB 流式计算摘要。支持 SHA-256／384／512、对应 SHA-3 和 BLAKE2b/s。控制文件上限 8 MiB，每包最多 50,000 个 ZIP 条目、2 GiB 声明解压大小，超出会给出错误。当前范围不含依赖解析、标签兼容性、现存环境、符号链接、Windows 文件语义、安装器特有的额外命令别名、包装脚本的实际字节或字节码。

## 复验与依据

[PyJWT 与 jwt 实例](evidence/public-wheels.md)可重放同名模块覆盖，提供四处重叠的原始 JSON。运行 `python3 -m unittest -v`。样例 wheel 为本项目原创、可再生，默认输出仅在指定目录内生成。源代码使用 Python 标准库，未嵌入第三方实现。实际使用的工具为 Python、unittest、ZIP、hashlib 和公开文档查询。需求案例、三个参照与难点见[立项与核心验证](evidence/design.md)，版本实测见[迭代记录](evidence/iterations.md)。
