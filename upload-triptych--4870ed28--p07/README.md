# 上传三联单

打包者把 `.changes` 与待上传目录交给命令行，即可逐件核对各段的文件名、尺寸和摘要。报告并列显示声明行号与磁盘读数。示例中，三个摘要全对，只有 `Files` 写成了 828 字节，磁盘和两个 SHA 段都给出 836。报告直接指向第 22 行。

## 运行

在本目录运行。需要 Linux 和 Python 3.9+ 标准库，日常核对可离线执行。

```sh
python3 triptych.py examples/clean/paper-folio_1.0-1_all.changes
python3 triptych.py --json --root examples/clean examples/conflict.changes
```

第一条使用清单所在目录，退出 0。第二条演示声明冲突，退出 1。[正常核对 JSON](evidence/clean.json) · [冲突报告](evidence/conflict.txt)

将命令末尾换成自己的 `.changes` 路径，用 `--root DIR` 指定独立工件目录。收到 `missing entry` 时按文件名检查缺行段，`size mismatch` 和 `digest mismatch` 都指明了与实测不符的声明行。每份报告核对所有已识别的工件，一件出错后仍输出其他工件的证据。

| 退出码 | 含义 |
| --- | --- |
| 0 | 工件集合、声明和实际字节均通过 |
| 1 | 完成核对，发现声明或工件问题 |
| 2 | 参数、文件访问或清单结构使核对无法进行。错误输出到 stderr |
| 130 | Ctrl-C 中止本次核对 |

## 核对规则

- 读取 UTF-8、单 stanza 的 `Format: 1.8`。字段名大小写不敏感。三个必需段为 `Files`、`Checksums-Sha1`、`Checksums-Sha256`。`Files` 的 section 和 priority 随声明保存，包括 byhand 和短横线取值。
- 按各段文件名的并集对齐。每件在各段都应恰好出现一次。每条合法声明保留物理行号，即使同名重复。支持可选 `Checksums-Md5/Sha224/Sha384/Sha512`；出现未知校验段会使核对失败。
- 只打开清单引用的平面文件名。拒绝路径分隔符和首字符不为 ASCII 字母数字的名字，以目录描述符打开工件，拒绝符号链接、目录、管道。单次流式读取同时计算全部摘要。核对开始与结束时的设备、inode、尺寸及纳秒级修改和状态时间。
- 接受明文和带完整边界的 OpenPGP cleartext 外壳。后者明确标示 `cleartext-envelope-unverified`。报告只说明本次读取的内容与声明的关系；认证上传者可使用带正确 keyring 的 `dscverify`。多工件目录只保证各文件读取时的观察，没有跨文件系统快照。
- 清单上限 16 MiB。工具核对上传清单中的工件字段，未声明的邻居文件、包内元数据和归档其他接收规则均在其范围之外。

## 实际资料与设计依据

| 参照 | 现场需求与已有做法 | 本工具如何使用 |
| --- | --- | --- |
| [Debian Policy §5.6.21、§5.6.24](https://www.debian.org/doc/debian-policy/ch-controlfields.html#checksums-sha1-and-checksums-sha256) | 清单要求三个段描述同一集合，Files 比 SHA 段多 section 与 priority | 按文件名连接，记录缺段、漏行、重行、尺寸分歧 |
| [dpkg-genchanges](https://manpages.debian.org/trixie/dpkg-dev/dpkg-genchanges.1.en.html) | 本机 dpkg 1.22.22 的 `/usr/bin/dpkg-genchanges` 第 498–507 行从同一组记录生成 Files 和 SHA 字段 | 随项目交付由该程序产生的样本，并可重新生成对拍 |
| [devscripts 的 dscverify](https://manpages.debian.org/bookworm/devscripts/dscverify.1.en.html) | 可按 keyring 验证签名，并核对列出的文件。手册给出成功/失败返回值 | 离线上传前调查提供逐条原始行与独立的本地读数，并明确外壳的认证状态 |
| [Debian FTP Team 的 dak](https://salsa.debian.org/ftp-team/dak/blob/master/daklib/checks.py) | 归档端会因缺少工件或散列校验失败而拒收 | 用户在提交之前可发现缺件和字节差异；归档端仍负责最终判断 |

## 验证与演进

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/v0.py
python3 -B examples/reemit.py
```

V0 用单段 SHA256 和尺寸核对同一工件，在第 22 行错误的清单上仍给出 True。[基线运行记录](evidence/v0.txt)

V1 改为三段全连接及单遍多摘要，冲突样本指向 `Files line 22`。12 项测试覆盖真实包、乱序多工件、重复声明、缺件、同尺寸字节改动、扩展段、路径越界、清单中断及读取中替换。测试直接用临时目录，不改动原始样本。可选的最后一条命令需要 Debian 的 dpkg-dev，使用样本源码目录的打包控制文件重新生成上传单，并逐字节比较。[测试代码](tests/test_triptych.py)
