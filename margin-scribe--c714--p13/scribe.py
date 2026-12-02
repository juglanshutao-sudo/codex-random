"""Classify boxed text lines and reconcile a human review sheet."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

from bands import propose

import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression

ROLES = ("body", "margin")
BOX = ("x0", "y0", "x1", "y1")
REGION = ("page", "id", *BOX, "label")
NAMES = ["width", "height", "off_center", "log_aspect", "ink", "upper_ink", "lower_ink", "row_variation"]
QUEUE = ["key", "page", "id", "crop", "prediction", "support", "review_first", "override"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def rows(path, fields):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or list(reader.fieldnames) != list(fields):
            raise ValueError(f"{path}: expected columns {','.join(fields)}")
        values = list(reader)
        if any(None in row or None in row.values() for row in values):
            raise ValueError(f"{path}: malformed row")
        return values


def csv_bytes(fields, entries):
    import io
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(entries)
    return buf.getvalue().encode()


def create_file(path, data):
    with Path(path).open("xb") as f:
        f.write(data)


def checked_box(row, size):
    box = tuple(int(row[k]) for k in BOX)
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1]):
        raise ValueError(f"out-of-page box for {row['page']}/{row['id']}: {box}")
    return box


def corpus(root):
    pages, images, seen = {}, {}, set()
    for p in rows(root / "pages.csv", ["page", "split", "image"]):
        name = p["page"]
        if not name or name in pages or p["split"] not in ("train", "holdout", "review"):
            raise ValueError("invalid page id or split")
        path = (root / p["image"]).resolve()
        if Path(p["image"]).is_absolute() or not path.is_relative_to(root.resolve()):
            raise ValueError("image must be within corpus")
        with Image.open(path) as source:
            image = source.convert("L")
        pixel_hash = digest(encode(image.size) + image.tobytes())
        if pixel_hash in seen:
            raise ValueError("duplicate page pixels; group copies under one page")
        seen.add(pixel_hash)
        pages[name] = dict(p, sha256=digest(path.read_bytes()), pixel_hash=pixel_hash)
        images[name] = image
    entries = rows(root / "regions.csv", REGION)
    identifiers = set()
    for r in entries:
        key = (r["page"], r["id"])
        if not r["id"] or key in identifiers or r["page"] not in pages:
            raise ValueError(f"invalid or duplicated region {key}")
        identifiers.add(key)
        checked_box(r, images[r["page"]].size)
        if r["label"] not in ("", *ROLES):
            raise ValueError(f"invalid label {r['label']!r}")
    return pages, images, entries


def ink_mask(pixels):
    """Otsu on grayscale. Uniform crops have no observable contrast."""
    hist = np.bincount(pixels.ravel(), minlength=256)
    total = pixels.size
    count = np.cumsum(hist, dtype=np.float64)
    moment = np.cumsum(hist * np.arange(256), dtype=np.float64)
    valid = (count > 0) & (count < total)
    if not valid.any():
        return np.zeros(pixels.shape, dtype=bool)
    objective = np.full(256, -1.0)
    objective[valid] = (moment[-1] * count[valid] - moment[valid] * total) ** 2 / (
        count[valid].astype(float) * (total - count[valid]))
    return pixels <= int(np.argmax(objective))


def features(image, r):
    x0, y0, x1, y1 = checked_box(r, image.size)
    width, height = x1 - x0, y1 - y0
    mask = ink_mask(np.asarray(image.crop((x0, y0, x1, y1))))
    profile = mask.mean(axis=1)
    band = max(1, height // 3)
    return [width/image.width, height/image.height, abs((x0+x1)/image.width-1),
            math.log(width/height), profile.mean(), profile[:band].mean(),
            profile[-band:].mean(), profile.std()]


def train(root, output):
    pages, images, entries = corpus(root)
    sample = [r for r in entries if pages[r["page"]]["split"] == "train"]
    labels = [r["label"] for r in sample]
    if set(labels) != set(ROLES):
        raise ValueError("train pages need labeled examples of both classes")
    values = np.asarray([features(images[r["page"]], r) for r in sample])
    center, scale = values.mean(axis=0), values.std(axis=0)
    scale[scale < 1e-9] = 1
    model = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    model.fit((values - center)/scale, labels)
    assert tuple(model.classes_) == ROLES
    result = dict(version=1, features=NAMES, mean=center.tolist(), scale=scale.tolist(),
                  weights=model.coef_[0].tolist(), intercept=float(model.intercept_[0]),
                  training_pages={p["page"]:p["pixel_hash"] for p in pages.values() if p["split"]=="train"},
                  label_counts=dict(Counter(labels)))
    create_file(output, encode(result))
    print(f"fit {len(sample)} lines on {len(result['training_pages'])} pages; {dict(Counter(labels))}")


def score(model, vector):
    transformed = (np.asarray(vector)-model["mean"])/model["scale"]
    z = np.clip(np.dot(transformed, model["weights"]) + model["intercept"], -40, 40)
    return float(1 / (1 + np.exp(-z)))


def summary(truth, guesses):
    matrix = {a: {b: 0 for b in ROLES} for a in ROLES}
    for a, b in zip(truth, guesses, strict=True):
        matrix[a][b] += 1
    breakdown = {}
    for role in ROLES:
        tp = matrix[role][role]
        predicted = sum(matrix[a][role] for a in ROLES)
        actual = sum(matrix[role].values())
        breakdown[role] = dict(support=actual, precision=tp/predicted if predicted else 0,
                               recall=tp/actual if actual else 0,
                               f1=2*tp/(actual+predicted) if actual+predicted else 0)
    return dict(confusion_actual_by_predicted=matrix, per_role=breakdown,
                macro_f1=sum(x['f1'] for x in breakdown.values())/2)


def classify(root, model_file, output, split, threshold):
    if output.exists():
        raise ValueError("output directory already exists")
    if not 0.5 <= threshold <= 1:
        raise ValueError("review threshold must be between 0.5 and 1")
    pages, images, entries = corpus(root)
    raw = model_file.read_bytes()
    model = json.loads(raw)
    if model["version"] != 1 or model["features"] != NAMES:
        raise ValueError("incompatible model")
    selected = [r for r in entries if pages[r["page"]]["split"] == split]
    if not selected:
        raise ValueError(f"no regions on {split} pages")
    stage = Path(tempfile.mkdtemp(prefix=".scribe-", dir=output.parent))
    try:
        (stage/"crops").mkdir()
        predictions, sheet, truth, guesses, widths, held = [], [], [], [], [], set()
        for r in selected:
            name = r["page"]
            image, page = images[name], pages[name]
            if name in model["training_pages"] or page["pixel_hash"] in model["training_pages"].values():
                raise ValueError("selected page appeared in model training")
            vector = features(image, r)
            probability = score(model, vector)
            guess = ROLES[int(probability >= 0.5)]
            support = max(probability, 1 - probability)
            box = checked_box(r, image.size)
            key = digest(encode([digest(raw), page["sha256"], name, r["id"], box]))[:24]
            crop = f"crops/{key}.png"
            image.crop(box).save(stage/crop)
            entry = dict(key=key, page=name, id=r["id"], crop=crop, prediction=guess,
                         support=f"{support:.6f}", review_first="yes" if support < threshold else "no")
            sheet.append(dict(entry, override=""))
            predictions.append(dict(entry, box=box, image=page["image"], source_sha256=page["sha256"],
                               crop_sha256=digest((stage/crop).read_bytes()), margin_score=probability))
            held.add(name)
            if r["label"]:
                truth.append(r["label"])
                guesses.append(guess)
                widths.append("margin" if vector[0] < 0.25 else "body")
        sheet.sort(key=lambda s: float(s["support"]))
        (stage/"review.csv").write_bytes(csv_bytes(QUEUE,sheet))
        (stage/"predictions.json").write_bytes(encode(dict(model_sha256=digest(raw), split=split,
                                      review_threshold=threshold, regions=predictions)))
        if truth:
            majority = max(ROLES, key=lambda role:model["label_counts"][role])
            metrics = dict(scored=len(truth), pages=sorted(held), learned=summary(truth,guesses),
                           majority=summary(truth,[majority]*len(truth)), width_rule=summary(truth,widths))
            (stage/"metrics.json").write_bytes(encode(metrics))
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    print(f"exported {len(sheet)} crops; {sum(s['review_first']=='yes' for s in sheet)} below {threshold:.2f}")


def merge(prediction_file, review_file, output):
    data = json.loads(prediction_file.read_bytes())
    expected = {r["key"]:r for r in data["regions"]}
    reviews = rows(review_file, QUEUE)
    if len(reviews) != len(expected) or {r["key"] for r in reviews} != set(expected):
        raise ValueError("review must contain exactly one row per original key")
    edited = 0
    for row in reviews:
        r = expected[row["key"]]
        if any(row[k] != r[k] for k in QUEUE if k != "override"):
            raise ValueError(f"changed review metadata for {row['key']}")
        override = row["override"]
        if override not in ("", *ROLES):
            raise ValueError("override must be blank, body, or margin")
        r["role"] = override or r["prediction"]
        r["decision"] = "human" if override else "model"
        edited += bool(override)
    data["human_decisions"] = edited
    create_file(output, encode(data))
    print(f"merged {len(reviews)} lines; {edited} human decisions")


def mark(root, page_id, line_id, box, label, output):
    pages, images, entries = corpus(root)
    if page_id not in pages or not line_id or any(r["page"]==page_id and r["id"]==line_id for r in entries):
        raise ValueError("unknown page or duplicate/empty line id")
    row = dict(page=page_id, id=line_id, **dict(zip(BOX,box)), label=label)
    checked_box(row, images[page_id].size)
    create_file(output, csv_bytes(REGION, [*entries,row]))
    print(f"added {page_id}/{line_id}; {len(entries)+1} region rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    fit = commands.add_parser("train", help="fit from labeled training pages")
    fit.add_argument("corpus",type=Path)
    fit.add_argument("model",type=Path)
    run = commands.add_parser("classify", help="write traceable crops and a review sheet")
    run.add_argument("corpus",type=Path)
    run.add_argument("model",type=Path)
    run.add_argument("output",type=Path)
    run.add_argument("--split",choices=["holdout","review"], default="holdout")
    run.add_argument("--threshold",type=float,default=0.8)
    reconcile = commands.add_parser("merge", help="apply only explicit human role decisions")
    for field in ("predictions","sheet","output"):
        reconcile.add_argument(field,type=Path)
    annotate = commands.add_parser("mark", help="add a labeled or unlabeled rectangle to a new regions CSV")
    annotate.add_argument("corpus",type=Path)
    annotate.add_argument("page")
    annotate.add_argument("id")
    annotate.add_argument("box",nargs=4,type=int,metavar="PIXEL")
    annotate.add_argument("output",type=Path)
    annotate.add_argument("--label",choices=ROLES,default="")
    bands = commands.add_parser("bands", help="propose line boxes within one or more page zones")
    bands.add_argument("image",type=Path)
    bands.add_argument("output",type=Path)
    bands.add_argument("--page",required=True)
    bands.add_argument("--zone",type=int,nargs=4,action="append",required=True,metavar="PX")
    bands.add_argument("--pitch",type=int,required=True,help="approximate vertical distance between adjacent lines in pixels")
    args=parser.parse_args()
    if args.action=="train":
        train(args.corpus,args.model)
    elif args.action=="classify":
        classify(args.corpus,args.model,args.output,args.split,args.threshold)
    elif args.action=="merge":
        merge(args.predictions,args.sheet,args.output)
    elif args.action=="bands":
        propose(args.image,args.output,args.page,args.zone,args.pitch,ink_mask)
    else:
        mark(args.corpus,args.page,args.id,args.box,args.label,args.output)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError) as exc:
        sys.exit(f"margin-scribe: {exc}")
