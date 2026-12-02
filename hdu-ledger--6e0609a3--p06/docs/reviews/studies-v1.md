# P06 独立验收 · HDU Ledger

评审人 `/root/review_studies`。冻结版本 `323f4b85a689a0e66989e951986987e6294bbeb2`。已复验主流程、独立标准库对照、真实归档样本和错误边界。正常读取与逐 HDU 校验达到目标，管道写入错误的退出码需修正。

**用途与出处。** 本人读过项目 README、`docs/references.md`、阶段记录、`hdu_ledger.py`、测试、生成器与演示源码。对照了 Seaman、Pence、Rots 原始提案第 2、3 节和 FITS 4.0 第 4.4.2.7 节。数据和包含完整的 2880 字节记录，大端 32 位一补加法及回卷进位正确。整 HDU 的通过值是负零。ASCII 串、两项独立可缺、全空格未定义均有依据。标准对特定 16 字符编码使用推荐措辞。HEASARC 的流水线校验和 Astropy 的可选验证体现了真实的交接需求。实际执行的外部参照是 CFITSIO。[原始校验提案](https://fits.gsfc.nasa.gov/registry/checksum/checksum.pdf) · [FITS 4.0](https://science.data.nasa.gov/sites/default/files/2026-05/fits-standard-version-4-le.pdf) · [ftchecksum](https://heasarc.gsfc.nasa.gov/docs/software/lheasoft/help/ftchecksum.html) · [Astropy 验证](https://docs.astropy.org/en/stable/io/fits/usage/verification.html)

**本人实测。** 在冻结副本执行了 README 的 unittest 入口（10 项全部通过，无跳过）、`examples/demo.py`、`tests/reference.py examples/night.fits` 以及独立生成器。生成物 SHA-256 为 `e14050d5f0935ba975d62e145e441afa8ecfdd43a884d63aca0598e8a76bdcf9`，与测试样本完全相同。文件输入与标准输入导出的 JSON 完全一致，三个数据和为 983297、66、623180804，CFITSIO 的三个 HDU 总和均为 4294967295。截去最后一字节后，CLI 返回 1，在 20159 定位缺失填充，保留前两个通过的 HDU。缺失路径返回 2。独立用 JSON CLI 与 CFITSIO 读取仓库归档的 Kepler 文件 `kplr008644288-2012277125453_llc.fits`，三段终点为 5760、498240、506880；数据和声明均缺，整段校验都通过，退出 3。CFITSIO 实测三个数据和分别为 0、3721367328、358。

**需要修正的管道结果。** README 约定输出发生 I/O 错误时退出 2。以下最小检查由本人执行，实际返回 120，stderr 为解释器退出时的 `BrokenPipeError`。短报告被 stdout 缓冲，真正的写入发生在 `main()` 的错误处理结束之后。在受处理范围内完成刷新，并处理结束时可能发生的第二次刷新。复验应覆盖表格和 JSON 两个输出入口。

```python
import os
import subprocess
import sys

read_fd, write_fd = os.pipe()
os.close(read_fd)
try:
    process = subprocess.run(
        [sys.executable, "-B", "hdu_ledger.py", "examples/night.fits"],
        stdout=write_fd, stderr=subprocess.PIPE,
    )
    print(process.returncode, process.stderr.decode())
finally:
    os.close(write_fd)
```

**需澄清的格式边界。** 给内置样本追加一个完整的 2880 字节空格块，程序报告三段校验通过，并在偏移 20160 报告无效的第四个 HDU，退出 1。FITS 4.0 第 3.5 节允许末尾存在受限制的特殊记录，后续用途须经 IAU FITS Working Group 批准。仅凭一个测试块无法证明其出处或内容得到批准。建议在 README 明确限定支持到最后一个常规 HDU，并将完整的非 XTENSION 尾块描述为未支持或未知尾部；仍需直报截断的常规 HDU，且不应据此认定任意尾部有效。[FITS 标准第 3.5 节](https://science.data.nasa.gov/sites/default/files/2026-05/fits-standard-version-4-le.pdf#page=11)
