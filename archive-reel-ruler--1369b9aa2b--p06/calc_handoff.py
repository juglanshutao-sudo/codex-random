"""用 LibreOffice Calc 交接胶片卷尺的单表清单。"""
import argparse
from contextlib import contextmanager
import csv
import math
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import xml.etree.ElementTree as ET
import zipfile

from ruler import FIELDS, RESULTS, verified_rows, verify


CSV_FILTER = "Text - txt - csv (StarCalc)"
# Calc filter options: comma, double quote, UTF-8, start row, column/type pairs.
# Type 2 imports a column as text, including cells that look like numbers.
TEXT_COLUMNS = "/".join(f"{i}/2" for i in range(1, len(FIELDS + RESULTS) + 1))
IMPORT = f"{CSV_FILTER}:44,34,76,1,{TEXT_COLUMNS},0,false,false"
EXPORT = f"csv:{CSV_FILTER}:44,34,76,1,,0,false,false,true,false,false,0,false,false"


@contextmanager
def calc_slot(timeout):
    if sys.platform != "linux":
        raise ValueError("电子表格交接队列目前仅支持 Linux。")
    import fcntl

    uid = os.geteuid()
    # Use one stable inode per user across checkouts, even when TMPDIR differs.
    directory = Path("/tmp") / f"archive-reel-ruler-calc-{uid}"
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        pass
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if info.st_uid != uid or info.st_mode & 0o077:
            raise ValueError(f"队列目录须归当前用户独占：{directory}")
        deadline = time.monotonic() + timeout
        waiting = False
        while True:
            if waiting and time.monotonic() >= deadline:
                raise TimeoutError(f"等待胶片卷尺的 Calc 队列超时（{timeout:g} 秒），本次未启动转换。"
                                   "可稍后重试，或在子命令前指定 --queue-timeout 秒数。")
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not waiting:
                    print("另一项胶片卷尺交接正在使用 Calc，等待队列。", file=sys.stderr, flush=True)
                waiting = True
                time.sleep(min(0.1, max(0, deadline - time.monotonic())))
        yield fd
    finally:
        # The foreground launcher inherits the same open file description. Closing
        # (rather than unlocking) keeps the slot occupied if the CLI exits first.
        os.close(fd)


def convert(source, stage, output_filter, input_filter=None, *, queue_fd):
    source = source.resolve()
    suffix = output_filter.split(":", 1)[0]
    for attempt in (1, 2):
        workspace = stage / str(attempt)
        outdir = workspace / "out"
        outdir.mkdir(parents=True)
        profile = (workspace / "profile").as_uri()
        command = [os.environ.get("SOFFICE", "soffice"), f"-env:UserInstallation={profile}", "--headless"]
        if input_filter:
            command.append(f"--infilter={input_filter}")
        command.extend(["--convert-to", output_filter, "--outdir", str(outdir), str(source)])
        result = subprocess.run(command, capture_output=True, text=True, errors="replace",
                                pass_fds=(queue_fd,))
        product = outdir / f"{source.stem}.{suffix}"
        try:
            info = product.lstat()
        except FileNotFoundError:
            info = None
        if info and stat.S_ISREG(info.st_mode) and info.st_size > 0 and result.returncode == 0:
            return product

        state = f"已有输出（{info.st_size} 字节）但转换未完成" if info else "未生成输出"
        detail = "\n".join(dict.fromkeys((result.stdout + "\n" + result.stderr).strip().splitlines()))
        failure = f"LibreOffice 第 {attempt} 次 {suffix} 转换{state}（进程退出码 {result.returncode}）。\n{detail}"
        # Only a missing artifact gets another native launch. Never retry partial or rejected data.
        if info is not None or attempt == 2:
            raise ValueError(failure)
        print(f"{failure}\n将使用新的临时目录和配置重试一次。", file=sys.stderr)


def check_returned(original, returned):
    with original.open(encoding="utf-8-sig", newline="") as source:
        expected = verified_rows(source)
    with returned.open(encoding="utf-8-sig", newline="") as source:
        message = verify(source)
        source.seek(0)
        actual = verified_rows(source)
    if expected.keys() != actual.keys():
        missing = sorted(expected.keys() - actual.keys())
        extra = sorted(actual.keys() - expected.keys())
        raise ValueError(f"与原清单 CSV 的卷号/速度不同：缺少 {missing!r}，多出 {extra!r}")
    for key, row in expected.items():
        for field in row:
            if actual[key][field] != row[field]:
                raise ValueError(f"{key!r} 的 {field} 与原清单 CSV 不符："
                                 f"{actual[key][field]!r}，原值 {row[field]!r}")
    return message


def check_sheet_count(workbook):
    try:
        with zipfile.ZipFile(workbook) as archive:
            root = ET.fromstring(archive.read("xl/workbook.xml"))
    except (KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
        raise ValueError("无法读取 XLSX 工作簿目录") from exc
    if len(root.findall("{*}sheets/{*}sheet")) != 1:
        raise ValueError("交接工作簿须只有一张清单工作表，以便完整导出")


def publish(source, target):
    # Write only verified output, and never replace an existing baseline or handoff.
    with source.open("rb") as incoming:
        outgoing = target.open("xb")
        try:
            with outgoing:
                shutil.copyfileobj(incoming, outgoing)
        except BaseException:
            target.unlink(missing_ok=True)
            raise


def require_new_output(path):
    if os.path.lexists(path):
        raise ValueError(f"输出路径已存在，请换一个新文件名：{path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue-timeout", type=float, default=120, metavar="秒",
                        help="等待本用户的 Calc 队列的秒数，默认 120；0 表示忙时立即退出")
    commands = parser.add_subparsers(dest="operation", required=True)
    pack = commands.add_parser("pack", help="将原清单按全列文本导入 Calc，生成新的 XLSX")
    pack.add_argument("catalog", type=Path, help="保管的原清单 CSV（20 列）")
    pack.add_argument("output", type=Path, help="新的 .xlsx 路径")
    receive = commands.add_parser("receive", help="导出回传工作簿，与原清单核对后生成新的 CSV")
    receive.add_argument("workbook", type=Path)
    receive.add_argument("catalog", type=Path, help="打包时保管的原清单 CSV（20 列）")
    receive.add_argument("output", type=Path, help="新的 .csv 路径")
    args = parser.parse_args()
    if not math.isfinite(args.queue_timeout) or args.queue_timeout < 0:
        parser.error("--queue-timeout 须为有限的非负秒数")

    try:
        packing = args.operation == "pack"
        suffix = ".xlsx" if packing else ".csv"
        if args.output.suffix.lower() != suffix:
            raise ValueError(f"输出文件名须以 {suffix} 结尾")
        require_new_output(args.output)
        with calc_slot(args.queue_timeout) as fd, TemporaryDirectory(prefix="reel-calc-") as folder:
            require_new_output(args.output)
            temp = Path(folder).resolve()
            if packing:
                workbook = convert(args.catalog, temp / "import",
                                   "xlsx:Calc MS Excel 2007 XML", IMPORT, queue_fd=fd)
            else:
                workbook = args.workbook
            check_sheet_count(workbook)
            returned = convert(workbook, temp / "export", EXPORT, queue_fd=fd)
            message = check_returned(args.catalog, returned)
            publish(workbook if packing else returned, args.output)
        print(f"{message} 已保存 {args.output}")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"交接失败：{exc}\n")


if __name__ == "__main__":
    main()
