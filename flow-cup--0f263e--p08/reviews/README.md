# 独立复验入口

在项目根目录以 Python 3.10 以上运行 `python3 -B -m unittest -v`。分别用 `python3 -B flow.py examples/fhwa.csv out-review-fhwa` 和 `python3 -B flow.py examples/shift.csv out-review-shift` 生成新输出，并与 evidence 中相应文件比较。变更某个罐的干重、重复击数或 NP 观察，确认问题行、保留结果及不同试样的隔离。用 `sha256sum -c evidence/v1.sha256` 核对版本。独立评审结论待填写。
