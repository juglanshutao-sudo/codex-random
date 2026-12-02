# 源码参照记录

2026-12-01 UTC 通过 GitHub 连接器实际读取以下源文件并检索与课题相关的实现。SHA 为返回的文件 blob，页面链接可能随默认分支更新。未运行上游仓库整套软件。选取的能力与差距见 candidates.md。

| 标识 | 文件 | 所读 blob |
| --- | --- | --- |
+| lapack | [Reference-LAPACK/lapack/SRC/dsgesv.f](https://github.com/Reference-LAPACK/lapack/blob/master/SRC/dsgesv.f) | `e9b4254fa08cf8a4e21262862d9d640eaf81d3c1` |
| scipy-lu | [scipy/scipy/scipy/linalg/_decomp_lu.py](https://github.com/scipy/scipy/blob/main/scipy/linalg/_decomp_lu.py) | `4fdcb6883751c8ec382797a7e7d42506ae70fab5` |
| mpmath | [mpmath/mpmath/mpmath/matrices/linalg.py](https://github.com/mpmath/mpmath/blob/master/mpmath/matrices/linalg.py) | `716ef9eb8de926f4104d753dd6a47b19082a25d4` |
| astropy | [astropy/astropy/astropy/timeseries/periodograms/lombscargle/core.py](https://github.com/astropy/astropy/blob/main/astropy/timeseries/periodograms/lombscargle/core.py) | `b4c140e9a58fc21b759e96d8b240cb41b24d1a79` |
| scipy-ls | [scipy/scipy/scipy/signal/_spectral_py.py](https://github.com/scipy/scipy/blob/main/scipy/signal/_spectral_py.py) | `5d749dd805c4677a22aafc5f98bf1e72f9f63a41` |
| gatspy | [astroML/gatspy/gatspy/periodic/lomb_scargle_fast.py](https://github.com/astroML/gatspy/blob/master/gatspy/periodic/lomb_scargle_fast.py) | `5ae1175d47bbe58760a9fed7bda246c5cd75c883` |
| fipy | [usnistgov/fipy/fipy/variables/cellVariable.py](https://github.com/usnistgov/fipy/blob/master/fipy/variables/cellVariable.py) | `7c60f1517ea4e7aea787d20f939cf1cbc5ecc5dc` |
| foam | [OpenFOAM/OpenFOAM-dev/src/finiteVolume/interpolation/surfaceInterpolation/schemes/harmonic/harmonic.H](https://github.com/OpenFOAM/OpenFOAM-dev/blob/master/src/finiteVolume/interpolation/surfaceInterpolation/schemes/harmonic/harmonic.H) | `3c49c6f9ce07c904bf8316ba13d7daa844b5c656` |
| moose | [idaholab/moose/framework/include/utils/MathFVUtils.h](https://github.com/idaholab/moose/blob/next/framework/include/utils/MathFVUtils.h) | `e91031326da1b4834c9af0925641e781c7c76eed` |
| lifelines | [CamDavidsonPilon/lifelines/lifelines/fitters/kaplan_meier_fitter.py](https://github.com/CamDavidsonPilon/lifelines/blob/master/lifelines/fitters/kaplan_meier_fitter.py) | `8d3f2b17dab44bda18653b0b5cb953c7714f2473` |
| statsmodels | [statsmodels/statsmodels/statsmodels/duration/survfunc.py](https://github.com/statsmodels/statsmodels/blob/main/statsmodels/duration/survfunc.py) | `6b1b2c726ae3dab5146f2416c4699aa01dd6bf49` |
| scipy-ecdf | [scipy/scipy/scipy/stats/_survival.py](https://github.com/scipy/scipy/blob/main/scipy/stats/_survival.py) | `cd6fbf3ce9c741bb10d8677e3e72db490767bb2a` |
# 替换方向的参照

2026-12-01 UTC 另读以下六份源码，链接定位至少一处实现。

| 标识 | 已读源码 | 文件 blob |
| --- | --- | --- |
+| stencil-sympy | [finite_diff.py](https://github.com/sympy/sympy/blob/master/sympy/calculus/finite_diff.py#L10) | `1c92a7aec3e34579e17bbc565d28440410c7cfa7` |
| stencil-numpy | [_function_base_impl.py](https://github.com/numpy/numpy/blob/main/numpy/lib/_function_base_impl.py#L1078) | `893728cb9c0bf92e2e4b8ff51d18a843370d7adf` |
| stencil-scipy | [_differentiate.py](https://github.com/scipy/scipy/blob/main/scipy/differentiate/_differentiate.py#L124) | `18cfde12d7bc854f7b8c6d7a1bc4c9182c2ec214` |
| tail-boost | [binomial.hpp](https://github.com/boostorg/math/blob/develop/include/boost/math/distributions/binomial.hpp#L85) | `49812a36885380ff4b489746c2c2c622b61231d8` |
| tail-numpy | [distributions.c](https://github.com/numpy/numpy/blob/main/numpy/random/src/distributions/distributions.c#L699) | `176acff9cad1c40300cc9d53bde22efcaec30daa` |
| tail-stan | [binomial_lpmf.hpp](https://github.com/stan-dev/math/blob/develop/stan/math/prim/prob/binomial_lpmf.hpp#L6) | `79a0f3b054a1e28f787fc9a51428d5ad56d9fcfd` |

