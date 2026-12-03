# V2 · 一次导入保全一份原始观察

V1 独立审查基线 d2670b5c1fe20d9b022b67e24b030c74c3d64ce3。追踪初审指出的重复键，JSON 解码入口现对每层对象拒绝重复，返回 2 并输出空报告；测试覆盖卷名、片段转录、嵌套的核实状态与日期。未知非 ASCII 字符不会因 Unicode 大写转换映成真实方形等符号。新增 mark_format，直接读到的 ST 可以保存为文字；明确的方三角仍可写为同样的图形代理字母。

源表覆盖范围在这一版为美、英、加。保存的测试和示例位于包中。运行核验：
 
```sh
sha256sum -c versions/v2/SHA256SUMS
mkdir -p /tmp/edge-year-v2
tar -xf versions/v2/source.tar.gz -C /tmp/edge-year-v2
cd /tmp/edge-year-v2
python -B -m unittest -v
```
