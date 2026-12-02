# 两个公开构件的离线复验

2026-12-01 从 PyPI 的项目版本 JSON 及其 files.pythonhosted.org 文件链接读取 PyJWT 2.10.1 与 jwt 1.3.1 wheel；对照索引 SHA-256 后，在临时目录中运行 WheelMap。不同于需求 issue 中的旧版本，这次检查的是下列两个确定构件。[PyJWT 版本文件](https://pypi.org/project/PyJWT/2.10.1/#files) · [jwt 版本文件](https://pypi.org/project/jwt/1.3.1/#files)

需要重新取样时，可以在有网络的机器只下载这两份 wheel，再将其带到离线机。项目源码不附第三方 wheel。

```sh
python3 -m pip download --only-binary=:all: --no-deps -d public-wheels PyJWT==2.10.1 jwt==1.3.1
python3 evidence/real_pair.py public-wheels > reproduced.json
```

复验脚本会先核对两份文件的预期 SHA-256，再调用产品入口。该脚本在正确重现预期冲突时成功退出。19 与 14 个文件各通过 18 与 13 份 RECORD 摘要。相同位置的 jwt/__init__.py、exceptions.py 和 utils.py 三处内容不同；py.typed 两份文件内容相同。完整报告保留具体成员、目标及摘要。[JSON 原始输出](real-pair.json)
