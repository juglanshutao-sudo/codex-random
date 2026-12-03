# P07 上传三联单 · V1 独立审查

审查人 `/root/review_tools`。被审提交 `9b16c4f6cbf86d12fb0efddf2a4ed4187a4452aa`，项目 `upload-triptych--4870ed28--p07`。在正常多摘要对照与尺寸冲突上通过。两项边界会影响收到 PASS 或 FAIL 后的判断。

## 需求和实现

Debian Policy 指定 .changes 工件集合及字段；dpkg-genchanges 读取上传目录获取尺寸和摘要；dscverify 还可以借助 keyring 检查签名。维护者在归档接收之前需要定位错段、缺件和错误字节。实现按文件名联接已解析行，用同一次读取计算多种摘要，保留原始声明行号。这里只检验本地文件及清单；本轮没有提交上传或验证签名。[Debian Policy](https://www.debian.org/doc/debian-policy/ch-controlfields.html) · [dpkg-genchanges](https://manpages.debian.org/trixie/dpkg-dev/dpkg-genchanges.1.en.html) · [dscverify](https://manpages.debian.org/bookworm/devscripts/dscverify.1.en.html)

## 运行与问题

dpkg-genchanges 1.22.22 重新产生的清单和样本逐字节一致。836 字节的包通过，三个系统摘要命令与清单相符。缺件返回 1，把 Files 的 836 改为 835 仍返回 1 并准确指到第 22 行，第二 stanza 返回 2。原项目的 12 项测试通过。[命令与输出](v1-raw.txt) · [原套件](v1-suite.txt)

1. 文件重命名为单字符 `a`，同步改三段及 Files 的 `byhand -`，工具返回 PASS/0。原生 Dpkg::Control 能读取，随后 Dpkg::Checksums 在解析该 SHA256 行时返回 25；相同命令可读原始清单。已确认两工具的兼容范围不同。可拒绝这种名称，或在结果中标明本地通过与该版本 dpkg 可读性。
2. 另建 4 字节 `ticket.txt`，在 SHA256 段多写一行 `bad 4 ticket.txt`。总体正确退出 1 并指出摘要无效，但逐件清单仅保留正常的 .deb，缺少 ticket.txt 的另外两段缺行及磁盘大小。原因是校验摘要失败时立即跳过，文件名虽已通过检验却未进入分组。建议在确认文件名后保留坏声明及行号，继续其他段和磁盘的调查。

复跑需 dpkg-dev、Perl 的 Dpkg 模块与 coreutils。在本目录执行 `python -B replay.py /path/to/upload-triptych--4870ed28--p07`。[探针](replay.py)
