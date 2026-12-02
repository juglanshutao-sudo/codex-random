# 样本与来源

Corpus Christi，USM00072251。美国国家气象局的探空测量，经 NOAA NCEI Integrated Global Radiosonde Archive（IGRA v2.2）发布。样本报头保留压力类来源 ncdc-nws 与非压力类来源 ncdc-gts。数据由美国联邦政府机构发布，本项目只摘录该美国台站的数值观测；论文的图和文字未随附。[NCEI 产品与数据集引文](https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive) · [IGRA v2 数据集 DOI](https://doi.org/10.7289/V5X63K0Q)

工作区于 2026-12-02 UTC 取得年内档案，当日约 18:49 UTC 摘取第一个报头和紧随的 371 条记录。未改动空格、顺序或换行。ZIP 成员名为 `USM00072251-data.txt`。原始服务会滚动更新。[单站 ZIP](https://www.ncei.noaa.gov/pub/data/igra/data/data-y2d/USM00072251-data-beg2026.txt.zip)

| 对象 | SHA-256 |
|---|---|
| 本次下载的 ZIP | `59a6b653ba3dcce55b0f4353fafefa3b469a793fdd6adef8b8e0457f471a79fc` |
| 随附单次样本 | `2e133314352675916e88ec61f9f9d451acdcf4cc68807f7a8101ef7e220e359d` |

在项目根目录重提取并检查字节。把原下载文件放在当前目录（滚动更新可能改变 ZIP 散列）。

```sh
python3 - <<'PY'
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
archive = Path('USM00072251-data-beg2026.txt.zip')
with ZipFile(archive) as bundle, bundle.open('USM00072251-data.txt') as f:
    header = f.readline()
    profile = header + b''.join(f.readline() for _ in range(int(header[32:36])))
print('ZIP',sha256(archive.read_bytes()).hexdigest())
print('sample',sha256(profile).hexdigest())
assert profile == Path('samples/corpus-christi-20260101-00.txt').read_bytes()
PY
```
