"""Build a standalone zip from the checked-out Git revision (Python 3.10+)."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path, PurePosixPath
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
BATCH_PATH = BATCH.relative_to(ROOT).as_posix()
START = f"""from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parent / '{BATCH_PATH}/serve.py'), run_name='__main__')
"""
GUIDE = """Fen 实验室 · 16 个项目

解压这个文件夹，在其中执行 python3 start.py（Windows 可用 py start.py）。
浏览器打开终端显示的本地地址。Ctrl+C 关闭本地服务器。
打开 _lab/batches/20261201-fen-781d/report.md 查看证据、依赖和逐项运行方式。
可使用 python3 start.py --port 3001 指定其他端口。
Python 3.10+ 可以启动目录。各项目的测试和可选依赖详见各自 README。
"""


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def package(target, rev):
    version = git('rev-parse', '--verify', rev + '^{commit}').decode().strip()
    stamp = datetime.fromtimestamp(int(git('show', '-s', '--format=%ct', version)), timezone.utc).timetuple()[:6]
    tree = git('ls-tree', '-rz', version).split(b'\0')
    blobs = []
    projects = set()
    for row in tree:
        if not row:
            continue
        info, raw = row.split(b'\t', 1)
        name = raw.decode('utf-8')
        mode, typ, oid = info.decode().split()
        if typ != 'blob':
            continue
        path = PurePosixPath(name)
        if len(path.parts) == 2 and path.name == 'project.json' and '--fen--p' in path.parts[0]:
            data = json.loads(git('cat-file', 'blob', oid))
            if data.get('batch_id') == BATCH.name:
                projects.add(path.parts[0])
        blobs.append((name, oid, int(mode, 8)))
    if len(projects) != 16:
        raise ValueError(f'{version} contains {len(projects)} batch projects')
    target.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(target, 'x', compression=ZIP_DEFLATED) as archive:
        def add(name, data, mode):
            item = ZipInfo(BATCH.name + '/' + name, stamp)
            item.create_system = 3
            item.external_attr = mode << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED)
        for name, oid, mode in blobs:
            if name.startswith(BATCH_PATH + '/') or name.split('/',1)[0] in projects:
                add(name, git('cat-file', 'blob', oid), mode)
        add('start.py', START.encode(), 0o100644)
        add('README.txt', (GUIDE + f'\nGit revision {version}\n').encode(), 0o100644)
    with ZipFile(target) as archive:
        if archive.testzip():
            raise ValueError('archive CRC validation failed')
        print(f'{version}: {len(projects)} projects, {len(archive.infolist())} files, {target.stat().st_size} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--rev', default='HEAD')
    options = parser.parse_args()
    package(options.output, options.rev)
