# 独立复验入口

V1 [独立报告](utility-v1.md)及[复现探针](probe_utility_v1.py)保留原貌。V3 在项目根目录运行以下命令，样例输出目的地需为新目录。

```sh
python3 -m pip install -r requirements-pdf.txt
sha256sum -c evidence/v3/source.sha256
python3 -B -m unittest -v
python3 -B reviews/probe_utility_v1.py
python3 -B flow.py examples/fhwa-1624.pdf review-form
python3 -B flow.py examples/reversal.csv review-inversion
```

复核反例需见反转两行、HOLD、保留 PL=19 及空 LL/PI；教材的 PL 缺测有上下文行。验证填写版 PDF 的字段映射、独立含水率和原表 36.3 的差额。V3 独立终审由评审人记录。
