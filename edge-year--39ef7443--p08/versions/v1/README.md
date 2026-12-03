# V1 · 逐段可核查的制造年报告

V0 用四种边码识别了周期外推失败情形。V1 引入完整的三国产地图形年份映射、独立观察、来源归属、区间凭证、原记录回显及可导出的机器报告。两组示例分别来自真实目录与合成检查台。此处保存作者交付基线，等待独立评审。

```sh
mkdir -p /tmp/edge-year-v1
tar -xzf versions/v1/source.tar.gz -C /tmp/edge-year-v1
cd /tmp/edge-year-v1
python -B -m unittest -v
python edge_year.py examples/bench.json
```

快照包含 CLI、源表、测试、样例、V0 探查和 V1 证据。测试环境为 CPython 3.12.14，全部依赖属于标准库。校验包的完整性可在本项目目录运行 `sha256sum -c versions/v1/SHA256SUMS`。
