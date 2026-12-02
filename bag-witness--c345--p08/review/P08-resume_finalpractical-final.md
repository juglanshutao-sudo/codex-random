# P08 馆藏包实操终审

通过。初审的重复 Payload-Oxum 已阻止验收，普通可重复字段保持通过。真实照片封包的十项摘要具备可回查的原行，两套实现均接受该包。

独立评审员 `/root/resume_finalpractical`，未参与实现。项目 `/workspace/lab-b91e/bag-witness--c345--p08`，提交 `d650700e52e3ce33e8e932a53cdd3fb74acb264f`，隔离目录 `/tmp/p08-review-1qpvbiyv/bag-witness--c345--p08`。Linux、CPython 3.12.14。运行 `python3 -B verify.py` 通过。

## 初审问题与回归

对初审原目录运行 `python3 -B witness.py --json /tmp/p08-review-zsvmjjz6/tmpzoaq4i77`。两个大小写不同的 0.0 声明产生 duplicate-oxum，第 2 行指回第 1 行，accepted=false。复制该空包，在副本中把第二个值改成 1.0，返回 1，产生重复声明和数值不符两项。另一个副本使用大小写不同的两条 External-Identifier 和一条合法 Oxum，返回 0。对应实现位于 witness.py 第 190–198 行，首次行号按保留字段登记。[RFC 8493 §2.2.2](https://www.rfc-editor.org/rfc/rfc8493.html#section-2.2.2)

教学包 `fixtures/folio` 的两件载荷合计 129 字节，9 项摘要相符。原来的 `fixtures/incoming` 得到 1 项载荷漏列及 4 项摘要错误，仍然暂缓接收。

## V3 外部实现与真实图像

运行 `python3 -B witness.py --checks fixtures/loc-reference` 得到 1 件 139367 字节图像、4 份清单、10 项匹配。用独立 Python 循环逐条按 manifest 和 line 读取清单原行，取所列文件原字节，用 hashlib 按行列出的算法计算；十项的路径、期望与实测全部吻合。图像的 SHA-256 是 b6df8058fa818acfd91759edffa27e473f2308d5a6fca1e07a79189b95879953。

核对本机上游检出 `/tmp/c345-bagit-reference` 的实际提交为 `4bd2713cedbe1f8e634567c20ef0dded9622011d`。包内图像与上游 test-data/loc 内同名原图逐字节相等。用独立的 `/tmp/c345-bagit-env/bin/python -B evidence/reference-check.py verify fixtures/loc-reference` 运行参照实现，返回 bagit-python 0.1.dev1+g4bd2713ce，validate 为 True。此包由参照程序用真实图像重新制作，可支持交叉工具完整性判断，移交者身份与馆方实际入库仍需其他证据。[美国国会图书馆测试集](https://github.com/LibraryOfCongress/bagit-python/tree/4bd2713cedbe1f8e634567c20ef0dded9622011d/test-data)
