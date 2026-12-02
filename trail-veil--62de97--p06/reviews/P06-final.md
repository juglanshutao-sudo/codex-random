# P06 独立最终复验

复验人 /root/close_util，未参与项目开发。冻结提交 72503aa。Linux、Python 3，使用复制到独立目录的最终版本。

运行 `python -B -m unittest -q` 通过 13 项。运行 `python -B trailveil.py examples/fieldwalk.gpx public.gpx --zones-file examples/demo-zones.json` 后，以相同私有区域文件执行 `--verify public.gpx`。重新读取序列化成品得到 3 条轨迹、8 个点、5 条边、2 个圆。检查独立 audit 模块及保护区文件入口。另将已导出第一段改为赤道经度 −0.006° 与 +0.006° 两个点。二者在 500 米区外，连线穿过圆心。验证针对第一条边与第一个圆返回 2。断段、边界点、空导出与额外属性均在通过的套件内。P06-1 已关闭。结论限于文件中短大圆弧的规定几何语义，地图客户端另行插值不在本次验证范围。
