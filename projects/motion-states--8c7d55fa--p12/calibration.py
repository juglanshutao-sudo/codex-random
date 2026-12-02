"""Finite-sample rank of a shift's negative mean predictive log density."""
import json
from pathlib import Path

import numpy as np

from engine import infer
from records import digest, observations, read_model, write_new_json

SCHEMA = "motion-calibration/1"


def calibrate(model_path, input_path, output):
    model, _ = read_model(model_path)
    data_hash = digest(input_path.read_bytes())
    saved = json.loads(model_path.read_text(encoding="utf-8"))
    if saved.get("settings", {}).get("training_sha256") == data_hash:
        raise ValueError("参考与训练文件相同，请使用独立参考班次")
    series = observations(input_path)
    rows = []
    for name, (_, values) in series.items():
        ll, _, _ = infer(model, values)
        rows.append(dict(sequence=name, n=len(values), score=-ll/len(values)))
    ref = {"schema":SCHEMA, "model_sha256":digest(model_path.read_bytes()),
           "data_sha256":data_hash, "shifts":rows}
    write_new_json(output,ref)
    return ref


def rank_shift(score, n, rows):
    peers = [row["score"] for row in rows if row["n"] == n]
    if not peers:
        return None, 0
    return (1 + sum(p >= score for p in peers))/(len(peers)+1), len(peers)


def load_reference(path, model_hash, data_hash):
    ref = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(ref,dict) or ref.get("schema") != SCHEMA or ref.get("model_sha256") != model_hash:
        raise ValueError("参考班次的模型版本不匹配")
    if ref.get("data_sha256") == data_hash:
        raise ValueError("待查与参考文件相同，请使用独立班次")
    rows = ref.get("shifts")
    if not isinstance(rows,list) or not rows:
        raise ValueError("参考班次不能为空")
    for row in rows:
        if not isinstance(row,dict) or type(row.get("n")) is not int or row["n"] < 1 or type(row.get("score")) not in (int,float) or not np.isfinite(row["score"]):
            raise ValueError("参考班次长度或测度无效")
    return rows
