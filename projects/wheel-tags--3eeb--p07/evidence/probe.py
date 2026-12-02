"""Run before the CLI: verify the library's expansion and installer preference."""
from packaging import __version__
from packaging.utils import parse_wheel_filename
from packaging.tags import parse_tag
from packaging.specifiers import SpecifierSet

raw = 'probe-1.10-12-py2.py3-none-any.win_amd64.whl'
name, version, build, tags = parse_wheel_filename(raw)
target = ['cp312-cp312-win_amd64', 'py3-none-win_amd64', 'py3-none-any']
print('packaging', __version__)
print(raw, sorted(map(str, tags)), 'build', build)
matches = [i for i, tag in enumerate(target, 1) if tags.intersection(parse_tag(tag))]
print('one-based preference matches', matches)
print('version range >=1.9,<2 matches', SpecifierSet('>=1.9,<2').contains(version))
assert len(tags) == 4 and matches == [2, 3] and version > parse_wheel_filename('probe-1.9-py3-none-any.whl')[1]
