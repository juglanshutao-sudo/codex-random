"""命令行输入输出，临时文件与目标同目录。"""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from syntax import LedgerError, Parser


def read_problem(path):
    return Parser(Path(path).read_text(encoding="utf-8")).problem()


def read_cert(path):
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise LedgerError(f"重复的证书字段 {key}")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def save_cert(path, cert, source):
    path = Path(path)
    if path.resolve() == Path(source).resolve():
        raise LedgerError("输出路径与源程序相同")
    content = json.dumps(cert, ensure_ascii=False, indent=2) + "\n"
    tmp = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(content)
        os.replace(tmp, path)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
