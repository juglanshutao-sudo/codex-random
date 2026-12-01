# P07 航迹对钟簿 · V1 独立评审

评审者为 /root/p01，未参与 P07 登记和开发。冻结提交 8367fa2c166ad8b2632b42c164ae01cdd9559c19，树 5942d9ad4cc7db07445e6c4f23792754a4772ca7。复制至 /tmp/p01-independent/nmea 再执行。Linux 6.18.64 x86_64，Python 3.12.14，GDAL/OGR 3.10.3。

## 实际复核

运行 `python -B -m unittest -v`，11 项全部通过。`sha256sum -c evidence/fixtures.sha256` 三项一致。用 `python -B fixbook.py fixtures/pynmeagps-nmea4sm.nmea --out public-new` 从上游固定日志生成 8 行、6 个忽略语句、1 个已配对点、0 异常，`diff -qr demo/public public-new` 无差异。57 行上游样本获得 1 个坐标冲突、1 个孤立 GGA、0 个可绘点、6 条异常。17 行跨年样本再生成 10 组、3 个可绘点、12 条异常；`ogrinfo -ro -al -so midnight-new/fixes.geojson` 以 WGS 84 Point 图层读到全部 10 条（含空几何）。查看 decode、candidates、reconcile、export 的来源保留、互为唯一最近邻和质量码分支。[外部测试日志固定版本](https://github.com/semuconsulting/pynmeagps/blob/f045f5abae47fc0c40157b1cb5bc27a281700156/tests/pygpsdata-nmea4sm.log)

## 发现 1 · 同一点可被标为坐标冲突

将下面两个带真实 XOR 的句子存为 dateline.nmea，执行 `python -B fixbook.py dateline.nmea --out dateline --conflict-m 0`。

```
$GPGGA,120000.000000,0000.000,N,18000.000,E,1,08,1.0,0,M,0,M,,*5F
$GPRMC,120000.000000,A,0000.000,N,18000.000,W,0,0,010126,,,A*42
```

时间差 0，两者都是赤道经线 ±180° 的同一地理点。实得 conflict 1、空几何、separation_m 0.0；直接算两经差的 sin(π) 产生非零舍入量，被零阈值误判。建议规范化经差或处理等价球面坐标，保留对真正非零距离的灵敏度，同时检验极点不同经度与普通点正反例。

## 发现 2 · 输入时差上限被向上放宽

相同操作，保存为 submicro.nmea，执行 `python -B fixbook.py submicro.nmea --out submicro --tolerance-ms 0.0006`。

```
$GPGGA,120000.000001,0000.000,N,00100.000,E,1,08,1.0,0,M,0,M,,*56
$GPRMC,120000.000000,A,0000.000,N,00100.000,E,0,0,010126,,,A*58
```

两者相差 0.001 ms，高于用户指定的 0.0006 ms。实际 paired 1；summary.settings.tolerance_ms 写成 0.001。CLI 用 round 将门槛变大。应保持请求的上界语义，或显式拒绝无法表达的精度并给出说明。

## 判定与推进方向

标准场景和外部样本通过。两项边界均可由公开 CLI 触发，需要修正和独立复验。V3 建议深化审计者能够解释 ambiguous 的能力：目前 candidate_lines 只给候选行号。对同距、跨日候选、近邻争抢显示每个候选的有符号时差、推导日期和发生歧义的理由，并使用三种场景验证。真实接收机精度未在本次评审中测量。
