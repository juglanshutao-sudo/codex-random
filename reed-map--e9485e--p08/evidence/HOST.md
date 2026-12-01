# LiquidSFZ 独立回放

下载并解压 LiquidSFZ 0.4.2 的官方源码 tar.bz2，SHA-256 为 fd93c122e3f92c83e82cd76050416d4e77c7bab3a91c84315bc249618d3d6e6e。构建使用 C++ 编译器及 libsndfile 的开发头和库。项目的日常编辑、试听和导出只需 Python。[上游发布](https://github.com/swesterfeld/liquidsfz/releases/tag/0.4.2)

在 LiquidSFZ 源码目录执行：

```sh
./configure --without-jack --without-lv2 --without-fftw
make -j3 -C lib
```

在 Reed Map 根目录执行（把 src 替换为源码绝对路径）。测量脚本需 NumPy。可在标准输出文件另选路径：

```sh
src=/path/to/liquidsfz-0.4.2
g++ -std=c++17 -O2 -I"$src/lib" evidence/host_probe.cc "$src/lib/.libs/libliquidsfz.a" -lsndfile -pthread -o /tmp/reed-host
OPENBLAS_NUM_THREADS=1 python3 -B evidence/check_host.py /tmp/reed-host /tmp/host_results.csv
```

实际执行使用 libsndfile.so.1 与其上游公开头文件，也可用等价的开发包。主机每个音符独立打开 instrument.sfz，取 24 kHz 双声道各 24,576 帧，左右声道求均值。比较前段 0.10–0.45 s 与原始单声道样本按理论半音比率重采样的参考波形，在 ±48 帧内取最大相关系数。被比对象由手写的四个预期样本指定。另触发范围外的 68 键检查静音。[采样程序](host_probe.cc) · [测量程序](check_host.py) · [实测](host_results.csv)
