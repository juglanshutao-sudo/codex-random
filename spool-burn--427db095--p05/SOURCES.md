# 来源与许可

示例 `examples/bp_case.gcode.gz` 来自 OctoPrint 项目文件分析测试夹具，为完整 Cura 切片，文件头注明 2014-09-16 15:27:27。2026-12-02 下载并用 gzip 无损压缩，解压后字节未经改写。原文件 1,651,044 字节，SHA-256 为 `c1d9f5c43a69e46bc8e19cd615af0f319d1afb6c5517e94b609d20ac49652dbd`。原仓库附 GNU AGPL v3，在此作为独立数据文件附带许可证及可读取的完整原始内容。[固定源码](https://github.com/OctoPrint/OctoPrint/blob/fd4f94786385e48a55554a19c1e3054475fcd9c1/tests/filemanager/_files/bp_case.gcode) · [随附上游许可证](examples/LICENSE-OctoPrint.txt)

真实切片的解析器、完整样本和测试均可离线使用。实测抽查该文件末尾 Cura 的压缩配置，filament_diameter=2.85、filament_flow=100.0、retraction_amount=4.5。以下命令核对样本、提取配置，并在不依赖本项目解析器的情况下读取第 43253 行。

```sh
python - <<'PY'
import base64, gzip, hashlib, pathlib, zlib
raw = gzip.decompress(pathlib.Path("examples/bp_case.gcode.gz").read_bytes())
lines = raw.decode().splitlines()
print(len(raw), hashlib.sha256(raw).hexdigest(), len(lines))
print(43253, lines[43252])
profile = next(x.split(":",1)[1] for x in lines if x.startswith(";CURA_PROFILE_STRING:"))
fields = zlib.decompress(base64.b64decode(profile)).decode().split("\x08")
print([x for x in fields if x.startswith(("filament_diameter=", "filament_flow=", "retraction_amount="))])
PY
```

其余 Python 源码、短校验输入、演示输出和说明由本项目编写。参照资料仅用于确认产品能力、需求和固件语义，未复制其实现。上游测试件为历史指令估算样本。

V2 的短夹具从 PrusaSlicer 的真实测试切片 test_vase.gcode 第 150–156 行摘取 7 条设置指令，保留参数、去除原行内注解，末尾另加 M83 和 2 mm 送丝便于手算。原文件由 PrusaSlicer 2.9.0-alpha1 生成，后续含 MK3MMU2 特有指令，这次只复现开头旅行参数。上游采用 GNU AGPL v3，随项目附同版许可文本。[固定样本](https://github.com/prusa3d/PrusaSlicer/blob/a765244dc9b12d8c2c9927596cf2a393bf67ff04/resources/test_data/test_vase.gcode#L150-L156) · [上游许可](https://github.com/prusa3d/PrusaSlicer/blob/a765244dc9b12d8c2c9927596cf2a393bf67ff04/LICENSE) · [M204](https://marlinfw.org/docs/gcode/M204.html) · [M205](https://marlinfw.org/docs/gcode/M205.html) · [M104](https://marlinfw.org/docs/gcode/M104.html)
