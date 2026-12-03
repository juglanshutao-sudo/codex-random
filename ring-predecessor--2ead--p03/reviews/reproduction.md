# P03 独立复现与反例

批次 `20261202-2ead8e54c8`，项目 `ring-predecessor--2ead--p03`。2026-12-03，评审任务 `/root/research_repro`，Linux CPython 3.12.14。评审者独立执行项目入口和对照，仅维护本审查记录。

## 初审文件 SHA-256

- `ring.py` — `ef7c46dc406a92eac0ce3d6057740798046207899f98ccbb048a935a84e9d5a4`
- `transfer.py` — `c7f884bee8273fc5e2b45e00603a8c1e55da60edc087223fa1421979a95f3947`
- `oracle.py` — `ab7ab6f24ed1eb0d145b2c523b172c3cadb3a0c95a4435d863a7eae7210c99a8`
- `experiment.py` — `a823f555ac17ec104749dd23aba320ba318fa9305f243acb5ace9bbafe406056`

## 完整复现

```sh
out=$(mktemp -d)
python3 -B experiment.py "$out/full"
cmp evidence/groups.csv "$out/full/groups.csv"
cmp evidence/targets.csv.gz "$out/full/targets.csv.gz"
cmp evidence/summary.json "$out/full/summary.json"
python3 -B probe.py > "$out/v0.csv"
cmp evidence/v0.csv "$out/v0.csv"
python3 -B -m unittest -v
```

全部四个文件逐字节一致，包括压缩的原始目标表。1,536 个规则与长度组合覆盖 32,256 个目标。18,534 个可达目标回放成功，7,122 个开放边界可达的目标在环上不可达。四项 CLI 测试通过。

## 独立外推检验

选择规则 0、1、30、54、90、110、150、170、204、255，设长度为 7，逐一运行 `python3 -B ring.py census RULE 7 --by-target`。复验器用三位字符串直接索引规则的二进制位，分别遍历 128 个带标号环和 512 个自由边界字符串。遍历环时将最后和最前的位分别接到首尾，枚举的输出按目标累加。每个规则的全部 128 个目标均与两种边界的 CLI 输出逐项相等，合计 2,560 个计数。

规则 51 为逐位取反。`python3 -B ring.py count 51 01 --repeat 3 --witness` 给出 1 个环前像、4 个开放前像，证人 101010 回放为 010101。显式查询 `count 90 0 --repeat 999999 --witness` 按公开上限退出 2。复现与反例责任通过。结论覆盖上述确定性对照，任意长度的计数结论仍依赖 README 的双射论证。

## 修正后独立复验

- `ring.py` — `268ad4d064103347a3dbd8d1f362487d4a8385d249257807dd0366454405a531`
- `transfer.py` — `c7f884bee8273fc5e2b45e00603a8c1e55da60edc087223fa1421979a95f3947`

对超长观测重新检验证人输出的边界。规则 0、图样 1、重复 100,001 次并请求证人时，入口成功返回闭合及开放前像数 0，证人及回放均为 JSON null。可达的规则 90 全零环在同一长度请求显式证人，按限制退出 2。规则 51 的 01 图样重复 50,000 次恰达显式上限，返回完整证人 (10)⁵⁰⁰⁰⁰ 和回放 (01)⁵⁰⁰⁰⁰。四项测试、32,256 个目标的完整研究及三个原始产物的逐字节比对再次通过。

## V3 按序号选择前像

- `ring.py` — `a2924312fb584b8f5ccc4ae6147e1fee7459ecb0a1eecafd2ec9eaef9236e1bc`
- `transfer.py` — `97330e92618700abd9c904b939f4285d953524c82ee0503ce5c2ba7fa1535499`
- `check_index.py` — `583c6b49e2afa9f6747032aa0e1fe57f630b220eb4d3731bc3fe894b462d8705`

执行 `python3 -B check_index.py`，输出与 `evidence/index-check.txt` 逐字节相同，2,540 个前像逐组覆盖。独立复验再选 3、22、106、126、184 五个规则，长度固定为 8。对每个可能前像直接按三个相邻位正向演化，按目标分组；组内依次比较位 7、0、1、…、6，得到文档规定的起始格对及后继顺序。全部 1,280 个序号对应的证人和回放均与 `query(..., index=i)` 相同。五个规则分别有 90、167、223、66、132 个可达目标。

命令行查询规则 0、图样 0、重复 4,096 次、索引 2⁴⁰⁹⁶−1 时，成功返回 4,096 个 1 构成的最后一个前像。重复 4,097 次请求索引 0、八格请求索引 −1 或 256，均以退出码 2 拒绝。V3 复现与反例责任通过。
