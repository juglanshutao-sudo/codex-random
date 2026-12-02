# P15 独立系统审查

评审任务 `/root/p16`；被评负责人 `/root/p15`。独立只读快照 `/workspace/review60/V1-P15`，对应提交 `87848d1ff0353e4b15d589096fcd5f6d8240bc5e`。核对范围为整数 5/3 正向系数、递归打包与重建、照片修改后的实际残差、单图 PGM 边界及可重读产物。

## V1 实跑

```sh
python -B -m unittest discover -s /workspace/review60/V1-P15/tests -v
cd /tmp/review-60-system-P15
python -B /workspace/review60/V1-P15/demo.py camera
python -B audit.py /workspace/review60/V1-P15
magick max-comment.pgm -depth 8 txt:-
```

作者的 6 项测试全通过。照片全尺寸重建与输入相同，独立从保存的相机原始栅格和修改后 JSON 图像中取出 15,875 对像素重新作差，变更量 10,413，最大绝对值 111，SSE 801,489。未使用作者的残差程序计算这组校核值。

独立系数探针用随机种子 160015、分别选自 `[1,2,3,4,7,12,17]` 的高与宽，生成全部 49 种尺寸的有符号大整数矩阵。对每一条线，周期 2n−2 折返到完整原序列，直接用差分与邻域更新公式计算各个输出；横向后纵向，递归替换左上象限。独立对照的是每一层的全部系数排列，49 个样本都逐项相等并精确重建。核心独立参考代码如下，单样本直接保留：

```python
def line(xs):
    n = len(xs)
    if n == 1:
        return xs[:]
    def u(i):
        t = i % (2*n-2)
        return xs[min(t, 2*n-2-t)]
    def d(i):
        return u(i) - (u(i-1) + u(i+1))//2
    return ([u(i) + (d(i-1)+d(i+1)+2)//4 for i in range(0,n,2)]
            + [d(i) for i in range(1,n,2)])
```

## P15-S1 · 合法 P5 最后一个头部注释被拒绝

位置为 `imageio53.py:read_pgm`，maxval 后的分隔处理。两种独立输入均在产生金字塔前报 `error: missing P5 header separator`，退出 1。8 位的有效值是 35，16 位的有效值是 291。普通头部后以井号、空格开头的两个 8 位栅格正确还原为 35 和 32。ImageMagick 对第一个带注释的同类样本独立解码为 gray(35)。复现命令：

```sh
python - <<'PY'
from pathlib import Path
Path('max-comment.pgm').write_bytes(b'P5\n1 1\n255# maximum grayscale\n\x23')
Path('max-comment16.pgm').write_bytes(b'P5\n1 1\n4095# header\n\x01\x23')
PY
python -B /workspace/review60/V1-P15/lift.py encode max-comment.pgm out8.json
python -B /workspace/review60/V1-P15/lift.py encode max-comment16.pgm out16.json
magick max-comment.pgm -depth 8 txt:-
```

PGM 引用 PBM 的注释规则，允许从栅格分隔符之前的井号起忽略注释，终止的 CR/LF 仍属于头部与栅格间的分隔。影响为规范内的正常导出无法进入后续分解流程。修正建议为单独处理紧贴 maxval 的注释，保留合法的首个井号、空白和 16 位样本，避免使用吞掉栅格字符的全局跳过空白逻辑。[PGM 规范](https://netpbm.sourceforge.net/doc/pgm.html) · [PBM 注释定义](https://netpbm.sourceforge.net/doc/pbm.html)

结论：所测提升、层级、可逆性和误差证据符合预期。P15-S1 需负责人修正并在后续冻结版本独立复验。此检查未做 JPEG 2000 容器互操作测试。

## V3 独立复验 · 通过

绑定 `/workspace/review60/V3-P15`，提交 `5fb5317a034b34b5f6238ad347a3189a9234e323`，评审任务仍为 `/root/p16`。新版本对 maxval 后紧贴的注释按终止符边界解析，新增记录轴顺序的分层格式、列优先分析及配对的逆变换与尺度读取。复核命令：

```sh
cd /tmp/review-60-system-P15
python -B -m unittest discover -s /workspace/review60/V3-P15/tests -v
python -B /workspace/review60/V3-P15/demo.py v3/camera
cd v3
python -B ../audit.py /workspace/review60/V3-P15
python -B /workspace/review60/V3-P15/tests/compare_orders.py
python -B /workspace/review60/V3-P15/tests/make_openjpeg_fixture.py regenerated.json
cmp regenerated.json /workspace/review60/V3-P15/tests/openjpeg-ll.json
python -B native.py /workspace/review60/V3-P15
```

- **P15-S1 已关闭。** 用最初失败的 8 位与 16 位头部注释复测，成功读回系数 `[[35]]` 与 `[[291]]`，退出 0。普通头后首字节井号和空格仍分别为 35、32。
- 9 项作者测试通过。V1 相同行优先照片仍得到全分辨率零误差及修改后 SSE 801,489。原先独立完整反射公式生成的 49 组有符号矩阵，逐系数及逆变换复验通过。
- 本机 Pillow 13.0.0 + OpenJPEG 2.5.4 实际重新编码/解码作者的 3 组图，保存的参考文件与冻结版逐字节相同。5 组 LL 的 152 个样本，行优先有 48 项差异，列优先有 0 项。
- 新独立样本使用 `random.Random(15162026)` 顺序构造 32×24、31×23、24×32 三张单通道图，每像素 `rng.randrange(91,153)`。每张图先写 P5，再用 Pillow `Image.frombytes('L',(w,h),raw).save(buf,format='JPEG2000',irreversible=False,num_resolutions=4)` 编码，在 0、1、2、3 级重新打开流、设置 `image.reduce=level` 并读取实际像素。对同样输入从 CLI 以 `encode --axis-order columns-first --levels 3` 保存金字塔，每一尺度用 `decode --scale` 写新 JSON。12 张原尺寸及缩小图的尺寸和逐值比较均一致；其中 9 张缩小图含 756 个 LL 像素。独立探针在 scratch 中执行，未写入冻结目录。

所测模型能独立运行、完整多尺度可逆并重播受损图的逐像素证据。原问题已关闭，V3 新增的轴顺序与实测外部基准相符，通过本次系统复验。覆盖边界为零原点、单分量、所测尺度；未将 JP2 全码流互操作列入项目承诺。
