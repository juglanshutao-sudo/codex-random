# python-chess 依赖

作者 Niklas Fiekas 等。发行名 chess，版本 1.11.2，许可 GPL-3.0-or-later。chess-1.11.2.zip 是可直接解包阅读的 Python 源码；包含上游发行包 chess/ 下所有 Python 模块和 py.typed，未改写其源码。完整许可见 COPYING。[上游项目](https://github.com/niklasf/python-chess) · [PyPI 发行页](https://pypi.org/project/chess/1.11.2/)

在项目根目录运行即可从官方源码重新生成。rebuild.py 先验证下载的 tar.gz 摘要，再按固定顺序、时间戳、属性写入不压缩的 ZIP。

```sh
python -m pip download --no-deps --no-binary :all: --dest . chess==1.11.2
python vendor/rebuild.py chess-1.11.2.tar.gz
python -c "from pathlib import Path; from hashlib import sha256; print(sha256(Path('vendor/chess-1.11.2.zip').read_bytes()).hexdigest())"
```

PyPI tar.gz 的 SHA-256 为 `a8b43e5678fdb3000695bdaa573117ad683761e5ca38e591c4826eba6d25bb39`。本项目 ZIP 的 SHA-256 为 `34fb85e372548d8ad1fb7a92a4dc28bd477dfeacfee69a132b99388020291d7f`。也可直接把[官方 tar.gz](https://files.pythonhosted.org/packages/93/09/7d04d7581ae3bb8b598017941781bceb7959dd1b13e3ebf7b6a2cd843bc9/chess-1.11.2.tar.gz)交给同一脚本，无须构建 Python wheel。
