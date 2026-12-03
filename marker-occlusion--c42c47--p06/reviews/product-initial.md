# 遮挡帧修复台 · 独立产品初审

评审人 `/root/practical_review`。冻结提交 `e773693b18846dfe461b322196a773b8cb2eee6a`，项目树 `5eef61f816855631f09d601dd5331bd9e5f63db2`。先只看轨迹图并记录判断，再检查源码，在独立目录实跑。环境为 Linux、Python 3.12.14、ezc3d 1.7.2、Matplotlib Agg。评审未修改作品。

## 审阅图及实际选段

三条位置曲线和证据轨共用帧号。只看图可判第一个拒绝窗的邻段 P95 超 8 mm，可找到 295–309 一带蓝绿色候选。125–129 一带的 P95 在容差内，但没有候选曲线；图本身无法解释该窗为何拒绝。CLI 才给出 `few_donors`。原始输入 masked.c3d 的 SHA-256 为 `6f5fa6db50882be7f1c24ed01ffbebff0d4b55e65d019de955067e31ede935ab`。

```sh
export PYTHONPATH=/tmp/c42p06-deps
python verify.py
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --out review
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --select 295:309 --out selected
```

重读导出 TRC 的结果为 `374 TRC rows; exactly 15 selected marker frames changed; RMSE 6.021 mm; refusal and overwrite guards OK`。实际 CLI 对三个窗依次给出 `80–94 refused holdout_error`、`125–129 refused few_donors` 和 `295–309 eligible selected`。正常可写入且保留未选择数据，拒绝段有机器可读理由。

## 待修与复验

**V2，显式区分邻段的两侧支持。** 在项目目录令 `x` 是 64 次重复的五点（mm）：目标 (10,20,40)，供体 (0,0,0)、(80,0,0)、(0,90,0)、(0,0,100)。将 `x[35:45,0]` 和 `x[45:60,1:4]` 设为 NaN。调用 `Rig(x,0,[1,2,3,4],(0,8)).review(8)`。左侧有 15 次有效预测，右侧 0 次，返回 `{'lo':35,'hi':45,'n':15,'p95':1.6280579355608324e-14,'reasons':[]}`。工单让操作者看到一个很小的误差和“可用”，读不出支持样本都来自较早时段。建议显式保存两侧样本数、各侧 P95 及单侧证据采用条件。验收包含左右镜像的单侧例、双侧充分例、校准重叠和真实步态，确认选段政策、数据、提示一致。

**V2/V3，导出图还原真正的选段决定。** 亲自打开原始图以及刚导出的 selected/review.png；上面两种运行的 review.png SHA-256 完全相同，均为 `22ee8e9f5beca0ddf0f5ac4779fa7ce3146198b85d5ff7ca08fcc6a070084d29`，但一个 TRC 填写了 15 帧，另一个保留空值。建议图中列出精确区间、拒绝主因与已选择状态，必要时给出简短表格。验收让审阅人只看两份导出的图即可区分哪份有写入、为什么拒绝 125–129，再和两份 CSV 和 TRC 逐项对应。

Qualisys QTM 和 Vicon Nexus 都把刚体与其他插补方式交给操作者选择，本品有可核验的逐窗工单和线性基线。ezc3d 的点残差与真实 TRC 重读已覆盖；缺少第二试次、摄像机掩码和现场操作者验证。此次初审没有把单一真实示例外推。保留两侧信息与图上选段的验收。
