# P16 方法与实现终验记录

批次 `create_batch 20261202-9b6d7c`，非 Dot，评审 `/root/review_method`。冻结提交 `336920009160a1150b7ff39df05314aeb4d16225`，项目树 `1236b60544b803a4adeeba3d672de241f667eff6`。Linux x86_64 6.18.64、Python 3.12.14。按 git ls-tree 列出的 43 个 blob 校验工作文件哈希，再拷到隔离目录执行。

## 上一轮缺陷与新增六例

```sh
python -B -m unittest discover -s tests -p 'test_*.py' -q
python -B tests/experiment.py > regenerated.csv
cmp regenerated.csv evidence/experiment.csv
python -B study.py > six.json
cmp six.json evidence/order-study.json
python -B study.py --html > six.html
cmp six.html static/order-study.html
```

8 项测试通过，450 行 CSV、六份原始证书及嵌入证书的独立网页均逐字节重建。逐个单独注入顶层 time、kind，航段 from、t₀、t₁、next_sheet、sheet、to、edge，末航段目的格、闭返时伪造 vertex，以及顶点情形的 sheet、corner、class，共 14 种。各自都在对应字段抛出 CertificateError。在优化模式将上一轮的 time、from、next_sheet 复合故障注入实验入口，也在首行 time 失败，仅有表头，零条数据。上一轮提出的具体变异已关闭。

独立按存档输入 h=[1,3,2]、v=[2,3,1]、初格 2，直接比较 (1−x)/速率与 (1−y)/速率，按交点顺序逐张应用 h、v。起点 (1/2,1/3) 给 R,U，像列 [2,1,3]，轨道 [2,1]；(1/3,1/2) 给 U,R，像列 [3,2,1]，轨道 [2]。中间的 (1/2,1/2) 同时击中第 2 格 NE，落入第 1 顶点类。三种输入在速度 1 的终止时刻为 2、1/2、1，速度 2 为 1、1/4、1/2。六份证书全部相符，比较固定粘合、起始格和方向斜率。

## 新发现的基线校验缺口

用独立的 1/gcd(|dx|,|dy|) 重新核查冻结 CSV 的全部 450 行，结果为 117 次准确、273 次提前、60 次顶点不适用。上述数值正确，但实验生成器用于得出这个结论的 base_period 字段尚未与输入核对。以下故障注入只改变这个字段：

```sh
python -B - <<'PY' > corrupted.csv
import runpy, sys
from src import voyages
sys.path.insert(0, 'tests')
original = voyages.solve
def corrupt(data):
    cert = original(data)
    cert['base_period'] = '0'
    return cert
voyages.solve = corrupt
runpy.run_path('tests/experiment.py', run_name='__main__')
PY
```

普通解释器成功退出，输出 450 行，基环面基线正确的计数降为 0，提前变成 390。另把 word 置空、orbit 置 None 同样不会触发全体样本的证书检查。六例专项测试覆盖其特定词和轨道。建议将 base_period 与正整数 gcd 的倒数、primitive 与输入的约化速度独立核对；若将此验证器用作完整轨道证书，还应从首个回合的局部步进及给定置换核对词、像列、起始循环。修复后，上述注入应在输出首个数据行前失败，正常 450 行保持一致。此基线下，原有问题和六例均通过；该证据生成缺口仍待复验。
