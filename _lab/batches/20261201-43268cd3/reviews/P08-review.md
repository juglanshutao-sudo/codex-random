# P08 独立交换流程评审

P11 负责人于 2026-12-01 在快照 fe53a06 审查 P08，未参与该项目开发。对比脚本的 Git 对象与审查副本，两者 SHA-256 均为 0a49ab64e9bf128c67cdfc7dff8104dbb2fdac1dac02c4afc126b71d047148d8。

在快照项目目录运行以下命令，结果目录均选取新路径。

~~~sh
python -B -m unittest discover -s tests -v
python -B seam_atlas.py fixtures/kilo.geojson /tmp/kilo-review
ogrinfo -al -so /tmp/kilo-review/geometry.geojson
~~~

9 项测试通过。实测 Kilo 生成 2 部件、1 切点，GDAL 独立读取为 1 项 Multi Line String，资料名、WGS84 以及 3 次观测属性可读。

另用标准输入送入带中文 properties 的 Feature，三维坐标依次为 [170,0,9]、[180,3,8]、[-180,7,5]、[-160,13,2]、[160,33,-2]、[170,35,-4]。检查边界行走和紧接的一次折返，报告 edge 2 的比例为 0，edge 3 的比例为 0.5，后者抵达点 [180,23,0]。输出再过一遍 CLI，切点数为 0，几何逐项相同。已存在输出目录及第二顶点纬度为 false 均退出 2，坏坐标未产生输出。源码检查确认切点使用有理数，中间位置以受控精度写出。

## 待改与复验

同一份 UTF-8 BOM 文件，路径读取成功，管道读取失败。可如下复现，分别使用新目录。

~~~sh
python -c "import sys;sys.stdout.buffer.write(bytes.fromhex('efbbbf')+open('fixtures/kilo.geojson','rb').read())" > /tmp/seam-bom.json
python seam_atlas.py /tmp/seam-bom.json /tmp/seam-path
cat /tmp/seam-bom.json | python seam_atlas.py - /tmp/seam-pipe
~~~

路径返回 0，管道返回 2 并显示 Unexpected UTF-8 BOM。影响可从 Windows 导出的带签名文件及在数据流中替换输入形式的批处理。README 将两种形式列为同一输入流程。目前路径显式使用 utf-8-sig，标准输入直接交给 json。建议在 CLI 两个入口统一首个 BOM 处理，保留对正文非法字符的拒绝。此项为入口兼容问题；上述几何、数据保真与交换检查通过。
