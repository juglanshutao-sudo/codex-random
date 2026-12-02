# Paula Map · MOD 编目台

在四声道 ProTracker 文件中定位图样、采样及其循环，输出可保存的文本或 JSON 清册。适合做音乐档案入藏检查，例如核对 1 号乐器声明了哪些循环字节、哪些图样写入了该槽号、同一图样在次序表中出现几次。离线运行，Python 3.9+ 标准库。源码与自写测试采用 MIT 许可。

```sh
python3 paula_map.py examples/openmpt-loader.mod
python3 paula_map.py --json examples/openmpt-loader.mod > catalog.json
python3 paula_map.py examples/openmpt-loader.mod --slot 1
./verify.sh
```

**读例。** OpenMPT 实物中图样 0 位于 [1084,2108)，次序 0 和 3 都指向它。槽 1 的 20 个显式单元按次序展开共 21 处，全段 PCM 为 [4156,5400)，循环为 [4156,4284)。另有三个空槽在图样中被点名，清册保留其名称及引用。所有文件范围均以零基字节、右端不含计。文本省略全空的槽，JSON 始终保留 31 个槽。[打开完整示例](evidence/loader.txt)

**作品实测。** AudioMonster 的《Nebulos》原件有 96 个次序、58 个图样和 9 个有数据的槽。可直接核对第 7 槽使用两字节无循环哨兵、其余 8 槽声明有效循环。该作品只保存生成的清册与来源，不随项目分发音频。固定上游版本、摘要及复核命令见下文。[打开作品清册](evidence/nebulos.txt)

## 需求与参照

2026-12-01 查阅以下工作流与实现。OpenMPT 的样本编辑器通过选择单个样本、检查波形和循环标记调整端点，ProTracker 的历史规范另列出次序表、图样和样本头。档案整理者据此可以逐个检查。将两者合为可比较的清册可减少重复打开槽位和手算字偏移，这是从公开工作流得到的用途推断，未经馆员访谈或计时实验。

| 参照与接触方式 | 借鉴与差距 |
| --- | --- |
| [OpenMPT 样本编辑手册](https://wiki.openmpt.org/Manual:_Samples)，阅读循环端点与 one-shot 行为章节 | 保留原始相对循环和文件绝对区间，支持批量核对。OpenMPT 还可编辑、试听及检查实际波形。 |
| [ProTracker MOD 历史格式说明](https://www.eblong.com/zarf/blorb/mod-spec.txt)，查阅 950/952 文件偏移、采样头和单元布局 | 按大端字解释采样长度，从单元的两个半字节还原槽位。格式文档还讨论回放速率与效果，此工具限静态编目。 |
| [pt2-clone 的 31 槽读取器](https://github.com/8bitbubsy/pt2-clone/blob/00f6b30365cc0885900e4efdfc7f1c770c2ec144/src/modloaders/pt2_load_mod31.c)，阅读源码 | 它扫描 128 个次序表字节，也会修复部分旧模块的循环。此处用文件总长验证边界，保留越界字段及诊断，便于溯源。未运行 pt2-clone。 |
| [OpenMPT 自身的加载器测试文件](https://github.com/OpenMPT/openmpt/blob/8647d88982ec1d3937b66a4b23bc59ab9e2b5c96/test/test.mod)，下载原件并实测 | 提供复现用的输入，其大小、名称、引用和循环反映上游用例。另以 FFmpeg 的 libopenmpt 解码器打开历史音乐。 |

## 口径与错误

接受原始 31 槽、64 行、四声道、M.K. 或 M!K!、未压缩 PCM。按物理图样读取 256 个单元，按显式槽位计数，再列出每个图样关联的活跃次序。图样、行与次序从 0 开始。一个没有写槽号的音高单元可能沿用上次乐器；跳转、图样循环与效果可改变实际播放路径。因此 order-cells 只表示按原次序表展开的显式次数。

两个候选图样数分别来自活跃次序最大值和完整次序表最大值，要求其中之一与文件末尾减全部采样字节的边界严格重合。空隙图样会列为无次序引用。若两个布局在字节层面完全相同，无法区分相同长度的尾随数据和合法负载。额外标签、截断、无法解释的布局、15 槽格式及打包变体超出支持范围。致命错误打印至 stderr，退出码 2。空槽引用、缺少活跃引用的样本及越界循环是可留档的发现，正常输出，退出码 0。循环长度 0 或 2 字节均视为关闭。

## 实物来源与复现

`examples/openmpt-loader.mod` 原名 test.mod，按 OpenMPT 项目 BSD 三条款随附原始文件及[上游许可](examples/OPENMPT-LICENSE.txt)。此仓库的测试与 `evidence/probe.py` 由项目编写。离线校验同时运行原始边界探查、正常与错误输入、文本对照和 JSON 重开。历史作品可按以下步骤另外核对；网络只用于下载。

```sh
curl -fL https://raw.githubusercontent.com/libxmp/libxmp/5c63c2f7809dc6f17342df738a3dde5ca65221c9/test-dev/data/p/nebulos.mod -o /tmp/nebulos.mod
echo 'bf3d3ef31ac0eb7861a6cb36074e218609b19cddb06d60848471949e82a0bf42  /tmp/nebulos.mod' | sha256sum -c -
python3 paula_map.py /tmp/nebulos.mod | diff - evidence/nebulos.txt
```

实测环境 Python 3.12.14、FFmpeg 7.1.5/libopenmpt。ffprobe 识别总时长 820.26 秒，ffplay 在 SDL 虚拟音频设备播放前 2 秒，此项验证解码与播放链路，未作主观听感判断。开发使用 Python、struct、unittest、sha256sum 和 FFmpeg。[阶段与复核记录](STAGES.md)

`--slot` 输出该乐器每个显式引用的原始四字节、文件偏移、图样、行、通道和次序。通道从 1 起算，同一图样多次出现时共用一条物理记录。[1 号槽的完整清册](evidence/slot1.json)

## 研发与评审

批次 P08 负责人 `/root/p08` 完成 V0 探查、V1 编目工具与真实样本验证。批次主智能体 `/root` 修复 V2 跨采样边界误判，并在 V3 加入逐格追溯。`/root/p10` 独立发现跨界问题，又在修正版本复查原反例和真实文件。P08 负责人另用 libopenmpt 读取《Nebulos》，比对槽 7 的 115 个物理格及全部 339 处次序引用，与 V3 清册一致。[独立审查与复验](reviews/p10.md) · [阶段及实样核对记录](STAGES.md)
