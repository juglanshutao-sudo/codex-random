"""用 LibreOffice Calc 交接胶片卷尺的单表清单。"""
import argparse
import csv
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import zipfile

from ruler import FIELDS, RESULTS, verified_rows, verify


CSV_FILTER = "Text - txt - csv (StarCalc)"
# Calc filter options: comma, double quote, UTF-8, start row, column/type pairs.
# Type 2 imports a column as text, including cells that look like numbers.
TEXT_COLUMNS = "/".join(f"{i}/2" for i in range(1, len(FIELDS + RESULTS) + 1))
IMPORT = f"{CSV_FILTER}:44,34,76,1,{TEXT_COLUMNS},0,false,false"
EXPORT = f"csv:{CSV_FILTER}:44,34,76,1,,0,false,false,true,false,false,0,false,false"


def convert(source, target_dir, profile, output_filter, input_filter=None):
    source = source.resolve()
    target_dir.mkdir()
    command = [os.environ.get("SOFFICE", "soffice"),
               f"-env:UserInstallation={profile.as_uri()}", "--headless"]
    if input_filter:
        command.append(f"--infilter={input_filter}")
    command.extend(["--convert-to", output_filter, "--outdir", str(target_dir), str(source)])
    result = subprocess.run(command, capture_output=True, text=True, errors="replace")
    suffix = output_filter.split(":", 1)[0]
    converted = target_dir / f"{source.stem}.{suffix}"
    # Some Calc conversion errors are reported as text with a zero exit status.
    if result.returncode or not converted.is_file() or not converted.stat().st_size:
        detail = (result.stdout + result.stderr).strip()
        raise ValueError(f"LibreOffice 未完成 {suffix} 转换。{detail}")
    return converted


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    pack = commands.add_parser("pack", help="将原清单按全列文本导入 Calc，生成新的 XLSX")
    pack.add_argument("catalog", type=Path, help="保管的原清单 CSV（20 列）")
    pack.add_argument("output", type=Path, help="新的 .xlsx 路径")
    receive = commands.add_parser("receive", help="导出回传工作簿，与原清单核对后生成新的 CSV")
    receive.add_argument("workbook", type=Path)
    receive.add_argument("catalog", type=Path, help="打包时保管的原清单 CSV（20 列）")
    receive.add_argument("output", type=Path, help="新的 .csv 路径")
    args = parser.parse_args()

    try:
        packing = args.operation == "pack"
        suffix = ".xlsx" if packing else ".csv"
        if args.output.suffix.lower() != suffix:
            raise ValueError(f"输出文件名须以 {suffix} 结尾")
        if os.path.lexists(args.output):
            raise ValueError(f"输出路径已存在，请换一个新文件名：{args.output}")
        with TemporaryDirectory(prefix="reel-calc-") as folder:
            temp = Path(folder).resolve()
            profile = temp / "profile"
            if packing:
                workbook = convert(args.catalog, temp / "import", profile,
                                   "xlsx:Calc MS Excel 2007 XML", IMPORT)
            else:
                workbook = args.workbook
            check_sheet_count(workbook)
            returned = convert(workbook, temp / "export", profile, EXPORT)
            message = check_returned(args.catalog, returned)
            publish(workbook if packing else returned, args.output)
        print(f"{message} 已保存 {args.output}")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"交接失败：{exc}\n")


if __name__ == "__main__":
    main()
