"""Regression for mixed-deal paper exports, using real files and commands."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from paper import PAGE_NAMES, print_pack
from post import Voyage
from verify import ROOT, cli, printed


def measure(directory,deal):
    assert printed(directory/"cards.svg","card")==deal.cards
    assert printed(directory/"journal.svg","ticket")==deal.orders
    data = tuple((directory/name).read_bytes() for name in PAGE_NAMES)
    assert all(deal.code.encode() in page for page in data)
    return data


def test(root):
    old=ROOT/"examples/ferry.json"
    newer=root/"new.json"
    cli("new",newer,"--seed",845,"--cards",10)
    first,second=(Voyage.load(src).deal for src in (old,newer))
    output=root/"paper"
    output.mkdir()
    for name in PAGE_NAMES:
        shutil.copy(ROOT/"examples"/name,output/name)
    before=measure(output,first)
    (output/"journal.svg").chmod(0o444)
    assert cli("print",newer,output,code=2)
    assert measure(output,first)==before
    (output/"journal.svg").chmod(0o644)
    print("第二页只读，旧版两份普通文件逐字节一致",first.code)
    original=Path.replace
    def fail_publish(path,dest):
        if path.name=="next":
            raise OSError("模拟指针切换失败")
        return original(path,dest)
    with patch.object(Path,"replace",fail_publish):
        try:
            print_pack(second,output)
        except OSError as exc:
            assert "模拟" in str(exc)
        else:
            raise AssertionError("未触发模拟故障")
    assert measure(output,first)==before
    print("旧版迁移后在最终切换处注入失败，两张仍为原始字节")
    archive=root/"deliver.zip"
    for src,deal in [(newer,second),(old,first),(newer,second)]:
        cli("print",src,output)
        pages=measure(output,deal)
        cli("print",src,archive)
        with ZipFile(archive) as z:
            assert tuple(z.namelist())==PAGE_NAMES and z.testzip() is None
            assert tuple(z.read(name) for name in PAGE_NAMES)==pages
        print("连续印制，目录与 ZIP 重新打开并逐字节核对",deal.code,len(deal.cards))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda src: cli("print",src,output),[old,newer,old,newer]))
    code=first if first.code.encode() in (output/"cards.svg").read_bytes() else second
    measure(output,code)
    print("四个并发印制进程结束后，两页来自同一航次")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temporary:
        test(Path(temporary))
