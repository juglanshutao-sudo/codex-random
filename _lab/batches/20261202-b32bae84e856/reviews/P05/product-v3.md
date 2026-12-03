# P05 · V3 包级依赖评审

**判定为需修订。** V1 的两类路径冲突已经关闭，多插件归因在完整的包树中通过。若一个真实插件被截短，V3 可能成功发布缺少该插件的清单，进而把包下限判得过低。

非作者于 2026-12-03 在独立临时目录验证。冻结提交 `d369c71cb182d9a6fbe5cf4cda8698f04cdb96c4`，项目树 `aa3e673217ca67647edd8472461396aa84c35aec`。使用 `git archive <提交>:symbol-floor--b32bae--p05`，Python 3.12.14，amd64，binutils 2.44-3、dpkg-dev 1.22.22、liblzma5 5.8.1-1+deb13u2。

## 已通过的门槛

沿用初审真实 liblzma 场景，令左右分别为 old.json 和 next.json。把原左场景复制为 protected.json 与 same.out，二者 SHA-256 均为 `c5023fc84e8a40c60bcb3e39c9dac62885f9921195cb9911ac84aac0486976f8`。运行 `compare protected.json next.json --json same.out --text same.out` 及 `compare protected.json next.json --json protected.json`，均退出 1，分别指出 `--text / --json`、`--json / left` 冲突，两个原文件的哈希保持一致。

`python3 -B -m unittest discover -s tests -v` 通过 19 项。`python3 -B scripts/package_replay.py --reports review/packages` 实编两个各含三个 ELF 的包树，并对每个包一次运行 dpkg-shlibdeps。两版各提取 3、4 个导入；zlib1g 均为 `1:1.2.0`；liblzma5 从 `5.1.1alpha+20110809` 升至 `5.4.0`，新责任人为 `usr/lib/archive/plugin.so` 的 `lzma_filters_free@XZ_5.4`，快照 xz.symbols 第 51 行。包级结果两侧均匹配 dpkg，新报告重开逐字节一致。

另将上轮两个真实 liblzma ELF 置于 `usr/lib/one/plugin.so`、`usr/lib/two/plugin.so`。第二个使用新导入。再将第二个复制到 `usr/lib/three/plugin.so`。单次整包提取按 2 个对象／3 个引用、3 个对象／5 个引用返回。两边下限均为 5.4.0，右侧 JSON 保留 two 和 three 两条并列责任路径。路径相同的 basename 可以区分，复制一份最高责任对象也没有虚增下限。

## 真实 ELF 截短后给出过低的完整结果

取上述尚无第三个插件的两对象目录，包根记为 damaged。保留上轮编译的原插件副本，仅对临时包目录执行以下操作。

```sh
python3 -B floor.py extract-package damaged -o retained.refs.json
sha256sum retained.refs.json
truncate -s 2048 damaged/usr/lib/two/plugin.so
readelf --dyn-syms --wide damaged/usr/lib/two/plugin.so
echo "$?"
python3 -B floor.py extract-package damaged -o retained.refs.json
echo "$?"
sha256sum retained.refs.json
```

GNU readelf 给出 `Error: Reading 1152 bytes extends past end of file for section headers` 和 `Error: the dynamic segment offset + size exceeds the size of the file`，进程退出 **0**。产品也退出 **0**，stderr 从 `2 dynamic ELF objects, 3 imported references` 改成 `1 dynamic ELF objects, 1 imported references`。目标清单的 SHA-256 从 `ecf2a387f13eaf8ca54cf2cbc38f3c14d8f30b435556d1d9077d97bc1b3d7791` 变为 `f0d98838c8f1b73b0e2d583e117e981d8e7c1b87e734b341001237b52bdbc640`。以该清单替换场景的 manifest，保持架构、快照、构建下限不变再 compare，原侧为 **complete / liblzma5 (>= 5.4.0)**，损坏侧为 **complete / liblzma5 (>= 5.1.1alpha+20110809)**。

`elf_refs.read_table` 只读进程退出码，后续在 stdout 找不到动态符号表时允许包扫描跳过。**复验门槛**为这份部分截断的真实 ELF 使提取返回非零，诊断定位到 two/plugin.so，已保存的三引用清单逐字节保持；全包只含正常可重定位对象、含正常动态插件加可重定位对象、有效两插件及并列最高责任的原结果仍符合文档。该发现已在冻结版本上反馈给作者。
