# Tariff Freeze · 定位发布归档差异

同一份源码打出两份不同校验和的 tarball 时，把两个文件交给此 CLI。报告列出变化的成员、左右值和两侧出现序号，并给出解释公共成员相对顺序变化的一组最少移动。适用于在发布候选复核或 CI 中取得了两份工件的维护者。

## 运行

核心只依赖 Python 3.10+ 标准库。已验证 Linux、Python 3.12.14。示例打包与测试另需 GNU tar（已验证 1.35）。无需安装或联网。

```sh
python3 tariff_freeze.py old.tar.gz new.tar.gz
python3 tariff_freeze.py --json old.tar.gz new.tar.gz > report.json
```

退出码 0 表示文件字节相同，1 表示发现差异，2 表示输入无效或命令使用错误。JSON 输出写 stdout，错误写 stderr。路径中的换行或控制字符在输出中转义。

### 亲自复核一次发布

以下命令用 GNU tar 将本工具实际源码和版本文件装入两份发行包。第二次模拟维护者升级版本，但在另一台机器按不同顺序、时间和 UID 打包。运行会在指定目录创建或更新两个示例文件。

```sh
python3 examples/build_pair.py /tmp/tariff-release-demo
python3 tariff_freeze.py /tmp/tariff-release-demo/build-a.tar /tmp/tariff-release-demo/build-b.tar
python3 -m unittest -v
```

预期定位到 VERSION 载荷一处、所有者两处、时间两处，以及一种最短单次移动。示例报告在 [evidence/v1-demo.json](evidence/v1-demo.json)。

## 如何读报告

- `identical` 表示两份完整归档 SHA-256 一致。`member-differences` 表示至少一个已比较的头字段、载荷、成员集合或公共成员顺序不同。`representation-only` 表示文件字节不同，而所比较的成员及其顺序一致。
- `changes` 按解析后路径组织。文件按逻辑载荷 SHA-256 和大小比较。链接比较目标名称；从不沿链接读取，也不落盘提取成员。uid、gid、uname、gname、mode、mtime、PAX 键、设备号和类型分别保留。PAX 修改时间以十进制字符进行精确比较。等值的不同拼写进入 equal_time_spellings，真正的纳秒变化才进入 time。
- 重复名称先匹配全部字段相同的成员，再匹配相同内容或链接目标，最后将剩余成员按出现顺序一一配对。同等候选优先取较早的一个。`pairing` 标识字段、内容或顺序推定。发生添加或移除时报告单侧序号和完整字段。配对是解释，不证明跨构建实体身份。
- 顺序仅比较配对成功的成员。保留一个最长递增子序列，让余项成为最小移动见证；新增排在首部不会让所有成员误报移动。最短解释可能有多个。一切下标和成员出现序号从 1 开始。
- `attribution.deepest_difference` 给出差异所在的最内层。`compression-only` 表示解码后的完整 tar SHA-256 相同，`tar-encoding` 表示 tar 字节不同而逻辑成员相同，`members` 表示有成员或排序差异。两个 gzip 的首个包头还列出 flags、mtime、XFL、OS 差异；同一报告可能同时含成员与包头变化。[实测 gzip 包头差异报告](evidence/v3-gzip.json)。
- 支持单卷普通 tar、gzip、bzip2、xz。bz2/xz 支持拼接完整压缩流，xz 流间与尾部允许 4 字节倍数的零填充。两者均拒绝杂质或截断的后续流。输入需有完整的两个 512 字节结束块，之后只能有零填充。适合本地可信发布工件，逻辑文件按块读取，索引及报告随成员数量增长。无需外部解析器。当前未深入比较内嵌归档、文件内部行变化、压缩器内部选项或未知 tar 类型。对于重命名报告增删。

## 立项与验证

登记编号 `20261201-b7f31-P05`，负责人 `/root/p05`，项目目录 `tariff-freeze--b7f31--p05`。价值来自真实的发布归档流程，能否缩短实际维护者的诊断时间仍未做用户测量。具体生产脚本、三个参照、已读范围和差距见 [参照与依据](evidence/references.md)。V0 至 V3 验证与未决项见 [迭代记录](evidence/stages.md)。

本项目代码和示例由项目作者编写。示例载荷直接取本目录源码，没有导入第三方归档。运行和生成流程使用 CPython 标准库、GNU tar，参照仅用于核对能力。

## 本批独立验收

已验证源码版本 [`eb36096c17`](https://github.com/juglanshutao-sudo/codex-random/tree/eb36096c17f077b8f9abf4ff02e4add50781623c/tariff-freeze--b7f31--p05)。独立审查记录见 [P05-p06](../_lab/batches/20261201-b7f31/reviews/P05-p06.md)、[P05-root](../_lab/batches/20261201-b7f31/reviews/P05-root.md)。
