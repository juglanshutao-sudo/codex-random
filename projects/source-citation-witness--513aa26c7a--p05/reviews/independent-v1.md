# P05 引文归址 · V1 独立审查

批次 20261202-513aa26c7a，审查任务 /root/practical，被审提交 `3f215186c8ae5312d52afbd70145a943fbd147af`。从该提交单独导出本项目，在 Linux x86_64、Python 3.12.14、Git 2.56.1 下运行。核对 briefs/P05.json、README.md、objects.py 的树序列化、witness.py 的 parse、SourceTree、inspect、line_report 与回执导出。

## 通过范围

用临时 Git 对象库和索引独立计算 dir、cnt。构造目录 d、文件 d.c、可执行的 d/x;y、指向树外的软链接，文件内放中文、CRLF、普通 LF 和无末尾换行的最后一行。目录 ID 为 70e733799c379dafd42a2f8a9cc7c704034f0972。论文复现者可直接将回执重开，抽取原第 1–3 行，CR 和末行均保留。单独删执行位只使 anchor 改为 mismatch。文件挪到 /new 后 path 为 missing，同时 matching_paths 找到新位置。用同名二进制文件替回时，content mismatch 与 binary_nul 分列。第 4 行越界时内容仍 match，经软链接的请求只返回 symlink_component，编码路径 /%2e%2e/file 返回 2。发布基线另验证空目录及含空子目录的树。本次离线静态 POSIX 夹具上的四项核心承诺通过。[核心对象规范](https://www.swhid.org/specification/v1.1/5.Core_identifiers/)

## 深化方向

将 `;visit=typo` 接到真实可核对引文后仍退出 0，整体 verdict 为 verified。declarations 中有 unverified_declaration，但用于读者交接时，不能区分语法上成立、等待取证的声明和根本不能指向快照的串。规格要求 visit 是 snapshot 类型的 core SWHID，无 origin 时应忽略该限定。当前产品明确只验证四项本地条件，这个问题属于回执表达和语法检查差距。验收应覆盖合法的 origin + snp、带 origin 的错误类型、以及没有 origin 的 visit，将三者在回执中区分，并使离线内容核对仍可使用。复现者无法用此回执证明远端归档存在，子模块与 rev 锚也在本轮范围之外。[限定符规范 §6.3.3](https://www.swhid.org/specification/v1.2/6.Qualified_identifiers/)

## 复跑与证据

在被冻结版本的项目目录运行以下命令，最后一条使用本审查目录下的探针。探针逐次启动正常 CLI，将标准输出写入独立 JSON 再读回；每行记录引文、退出码和四项状态。

```sh
python3 -B v0_oracle.py
python3 -B verify.py
python3 -B reviews/probe-practical.py
```

[独立探针](probe-practical.py) · [8 次实际回执摘要](probe-practical.txt) · [原有验证重跑](replay-practical.txt)
