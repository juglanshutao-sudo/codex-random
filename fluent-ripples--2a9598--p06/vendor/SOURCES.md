# 固定的离线依赖

| PyPI 原包 | SHA-256 | 收录内容 |
|---|---|---|
| fluent.syntax-0.19.0-py2.py3-none-any.whl | b352b3475fac6c6ed5f06527921f432aac073d764445508ee5218aeccc7cc5c4 | fluent/syntax，原样提取，Apache License 2.0 |
| typing_extensions-4.12.2-py3-none-any.whl | 04e5ca0351e0f3f85c6853954072df659d0d13fac324d0072316b67d7794700d | typing_extensions.py，原样提取，许可证取自 wheel |

在线核对原包可运行以下命令。日常使用只需本项目内的源码。

```sh
python3 -m pip download --only-binary=:all: --no-deps -d /tmp/ripples-wheels fluent.syntax==0.19.0 typing_extensions==4.12.2
sha256sum /tmp/ripples-wheels/*.whl
```

[Project Fluent Python 0.19.0](https://pypi.org/project/fluent.syntax/0.19.0/) · [typing_extensions 4.12.2](https://pypi.org/project/typing-extensions/4.12.2/) · [Apache License](fluent.syntax-LICENSE.txt) · [typing_extensions 许可证](typing_extensions-LICENSE.txt)
