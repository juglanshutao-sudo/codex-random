# 歌单迁移簿

硬盘换了盘符、NAS 目录重排之后，用旧 M3U/M3U8 和新的文件树找回歌单。扫描按原始行号呈现结果，含重复曲目、候选路径和匹配依据。人工选择可另存，之后再导出。

## 五分钟试跑

需要 Python 3.10+ 与支持硬链接的本地输出文件系统。实测 Linux、Python 3.12.14；仅使用标准库。以下命令在本目录运行。

```sh
python3 examples/demo.py
python3 resettle.py --help
```

演示在临时目录合成四个不同的一秒 WAV，加载 examples/old.m3u8，处理第 6 行冲突，然后将整库搬到另一目录，重开歌单并读取全部本地 PCM。结束后会清理临时文件。

## 恢复自己的歌单

```sh
python3 resettle.py scan old.m3u8 ./新曲库 scan.json --old-root 'M:\Music'
python3 resettle.py show scan.json
python3 resettle.py choose scan.json 6 '现场/合奏.wav' reviewed.json
python3 resettle.py export reviewed.json ./新曲库 ./新曲库/旅途.m3u8
python3 resettle.py verify ./新曲库/旅途.m3u8 ./新曲库
```

第 6 行和候选名为演示值，实际请照 show 的行号与完整候选填写。多个冲突可接续 choose，每次写新的 JSON；无冲突可直接 export scan.json。请使用尚不存在的输出文件名及已存在的父目录。JSON 存有原歌单路径，分享前可检查内容。

优先采用旧根映射或相对路径全匹配，再比较从文件名往上的连续路径分量，忽略大小写与 Unicode 组合形式差异。唯一最高分自动选中；同分阻止导出；没有同名文件会标记 missing，可在确认新文件后使用 map。扫描跳过符号链接。复开期间更换目录位置无碍，只需向 export 传入新的库根；候选发生变化需重扫。

默认读 UTF-8（可带 BOM），旧 M3U 可指定 `--encoding cp1252` 或 `--encoding gbk`。保留注释、空行和 HTTP(S) 流；输出 UTF-8/LF，路径相对于输出歌单，须与库一起搬动。流地址不联网验证。针对本地曲目列表，拒绝 HLS。仅验证路径存在，不判断音频版本、标签或内容哈希。

## 曲目完全改名时

如果第 2 行原名为 tape-a.wav，试听或查阅改名清单确认新名称后，登记相对于新库的路径与依据。每个位置独立选择，已有的迁移簿继续保留。

```sh
python3 resettle.py map scan.json 2 ./新曲库 '排练/夜场.wav' confirmed.json --note '已试听并核对 A1 换名记录'
python3 resettle.py show confirmed.json
python3 resettle.py export confirmed.json ./新曲库 ./新曲库/排练单.m3u8
python3 -B examples/renamed.py
```

show 并列显示旧引用、新路径、备注和新文件的 SHA-256。人工负责确认录音身份，哈希用于检查确认后是否换过内容。map 只接受 missing 行与库内普通文件，拒绝越界路径及符号链接。仅验证最终相对引用时使用 verify；需要验证人工确认的内容时再从迁移簿 export。V1 的迁移簿仍可重开。

## 源码和证据

- [实现与命令入口](resettle.py)
- [实际需求、三个参照与验收设计](docs/research.md)
- [V0 可执行探查](evidence/probe.py) · [原始输出](evidence/v0.txt)
- [V2 外审用例修复回放](evidence/v2.txt) · [V3 完整改名演示输出](evidence/v3.txt)
- [V1 命令行演示](examples/demo.py) · [实测输出](evidence/v1.txt)

本目录代码、示例歌单、脚本生成的合成音频及自编说明均采用 [MIT 许可](LICENSE)。参照来源保留原许可。

## 独立验收

复验源码为 `2da0051153d2`，项目树为 `4a5b23b860c8`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P08/)。
