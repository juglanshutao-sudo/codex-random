# Table Reed 既有 CLI 与 bank 回归

两份源码分别运行了 13 条既有命令。使用相同的相对输入、输出名和同一 Python 环境，两端的退出码、stdout、stderr 完全一致。27 个原有示例文件逐个与基线比对。两次命令执行结束后，工作目录中的 85 个文件名称及 SHA-256 全部相同。[实测记录](result.json)

| 输入或操作 | 实测结果 |
| --- | --- |
| 原 Estuary bank | 21 个文件，17 × 1024。保留旧 manifest 的原始字节，两端都能执行 audit。 |
| 固定 17 帧 build | 两端各生成 21 个文件。新 manifest 含有 fit。其余产物（含合并 WAV、17 个单帧和谱表）与已保存示例相同。 |
| 默认 build | 两端均自动选择 9 帧，生成的 13 个文件全部相同。 |
| 4 秒、196 Hz scan | 两端生成的 WAV 与分发的 estuary-scan.wav 逐字节一致。 |
| import-wave | 从 packed.wav 恢复的 JSON 与分发的 recovered.json 相同。重建出的 17 帧 bank 通过两端的 audit。另用 157 样本外部周期验证显式导入至 2048 样本时两端 JSON 一致。 |
| 既有错误路径 | 重复创建 bank 或 scan 输出、缺省长度导入无 cue 的单帧均以相同错误退出。 |
| export-surge | 新命令在 bank 外生成的文件与分发的 Estuary-Surge-XT.wav 字节相同。重复写该文件与写原 packed.wav 均被拒绝。损坏一个单帧后导出失败。三次失败后目录的文件集合及内容都与对应调用前一致。 |

校验器从每个 bank 独立解析 RIFF 长度、chunk 顺序、单声道 48 kHz PCM24 格式及每个 cue 的六个字段，并逐帧比较单周期 WAV 的 PCM 数据与合并 PCM 的对应切片。记录中的树摘要取该目录下“相对路径到文件 SHA-256”的映射，使用排序键、无空白的 JSON（UTF-8）序列化后再计算 SHA-256。四份 bank 各有独立的完整 WAV、cue、PCM 数据、单周期集合及元数据摘要。[脚本](verify.py)

## 复跑

在候选项目目录运行。脚本从 Git 对象读取固定提交 `2cb25abb990d5c673b575d37a2c48078cc350a00` 的项目树 `c580100d40eb73e36155c990bb6ae06a74eb01e2`。所有 CLI 输入和产物放在临时目录。成功时输出完整 JSON，任意校验失败则以非零状态退出。

```sh
python evidence/surge-contract/verify.py > /tmp/table-reed-contract.json
cmp /tmp/table-reed-contract.json evidence/surge-contract/result.json
```

归档内复跑时，从另一份包含基线对象的仓库提取项目到新建的临时目录，再将其作为显式输入。脚本同时校验基线程序及全部原示例的固定摘要。以下命令在已解包的候选项目目录执行，将 /path/to/repository 替换为基线 Git 仓库根目录。

```sh
base_dir=$(mktemp -d)
git -C /path/to/repository archive c580100d40eb73e36155c990bb6ae06a74eb01e2 | tar -x -C "$base_dir"
python evidence/surge-contract/verify.py --baseline "$base_dir" > /tmp/table-reed-archive-contract.json
cmp /tmp/table-reed-archive-contract.json evidence/surge-contract/result.json
```

本次实测使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。Git 提取与显式输入两种方式生成了相同的 JSON。在其他依赖版本下，脚本仍会逐项比较同环境的两端结果；记录包含依赖版本与浮点计算后文件的摘要。
