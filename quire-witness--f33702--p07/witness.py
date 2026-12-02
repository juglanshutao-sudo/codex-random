"""A source-indexed collation model. Position IDs refer to materials in one quire."""
import json
from pathlib import Path


class RecordError(ValueError):
    pass


def fields(obj, required, optional, at):
    if not isinstance(obj, dict):
        raise RecordError(f"{at}: expected an object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise RecordError(f"{at}: missing {sorted(missing)}; unexpected {sorted(extra)}")


def label(value, at):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise RecordError(f"{at}: expected nonempty printable text on one line")
    return value


def items(value, at, empty=False):
    if not isinstance(value, list) or (not empty and not value):
        raise RecordError(f"{at}: expected {'a' if empty else 'a nonempty'} list")
    return value


def choice(value, options, at):
    if value not in options:
        raise RecordError(f"{at}: expected one of {', '.join(options)}")
    return value


def read_record(path):
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise RecordError(f"repeated JSON field: {k}")
            obj[k] = v
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def analyse(doc):
    fields(doc, ["version", "object", "sources", "quires"], [], "record")
    if type(doc["version"]) is not int or doc["version"] != 1:
        raise RecordError("expected record version 1")
    label(doc["object"], "object")
    if not isinstance(doc["sources"], dict) or not doc["sources"]:
        raise RecordError("sources: expected a nonempty dictionary")
    for k, v in doc["sources"].items():
        label(k, "source key")
        label(v, f"source {k}")

    def citations(row, at):
        refs = items(row["sources"], at + ".sources")
        for ref in refs:
            label(ref, at + ".sources")
            if ref not in doc["sources"]:
                raise RecordError(f"{at}: undefined source {ref}")
        if len(set(refs)) != len(refs):
            raise RecordError(f"{at}: repeated source")
        return refs

    quires = []
    seen = set()
    for q in items(doc["quires"], "quires"):
        fields(q, ["id", "leaves", "relations"], [], "quire")
        name = label(q["id"], "quire.id")
        if name in seen:
            raise RecordError(f"repeated quire {name}")
        seen.add(name)
        materials = {}
        position_order = []
        for i, leaf in enumerate(items(q["leaves"], name + ".leaves"), 1):
            pos = str(i)
            at = f"quire {name}, position {pos}"
            fields(leaf, ["status","folio","material","sources"], ["remnant","original","absent_folio"], at)
            status = choice(leaf["status"], ["present","added","replacement","missing"], at)
            folio = leaf["folio"]
            if folio is not None:
                label(folio, at + ".folio")
            if status == "missing" and folio is not None:
                raise RecordError(f"{at}: missing material cannot have a current folio")
            if ("remnant" in leaf) != (status == "missing"):
                raise RecordError(f"{at}: remnant is required only on missing material")
            if ("original" in leaf) != (status == "replacement"):
                raise RecordError(f"{at}: replacement needs its original material record")
            form = choice(leaf["material"], ["singleton","unknown"], at + ".material")
            remnant = ""
            if status == "missing":
                remnant = choice(leaf["remnant"], ["stub","unseen","unrecorded"], at)
            materials[pos] = dict(id=pos, position=i, status=status, folio=folio,
                                  form=form, remnant=remnant, sources=citations(leaf, at))
            if "absent_folio" in leaf:
                if status != "missing":
                    raise RecordError(f"{at}: absent_folio applies only to absent material")
                materials[pos]["absent_folio"] = label(leaf["absent_folio"], at + ".absent_folio")
            position_order.append(pos)
            if status == "replacement":
                original = leaf["original"]
                fields(original, ["remnant","sources"], ["absent_folio"], at + ".original")
                remnant = choice(original["remnant"], ["stub","unseen","unrecorded"], at)
                key = pos + ".original"
                materials[key] = dict(id=key, position=i, status="superseded", folio=None,
                                      form="unknown", remnant=remnant, sources=citations(original, at))
                if "absent_folio" in original:
                    materials[key]["absent_folio"] = label(original["absent_folio"], at + ".original.absent_folio")
        relations = []
        edges = set()
        partners = {}
        for i, rel in enumerate(items(q["relations"], name + ".relations", empty=True), 1):
            at = f"quire {name}, relation R{i}"
            fields(rel, ["ends","certainty","sources"], [], at)
            ends = items(rel["ends"], at)
            if len(ends) != 2 or not all(isinstance(x,str) and x in materials for x in ends):
                raise RecordError(f"{at}: expected two local material IDs")
            a, b = sorted(ends, key=lambda x: materials[x]["position"])
            if materials[a]["position"] == materials[b]["position"]:
                raise RecordError(f"{at}: endpoints must occupy distinct positions")
            if (a,b) in edges:
                raise RecordError(f"{at}: duplicate relation")
            if any(materials[k]["form"] == "singleton" for k in [a,b]):
                raise RecordError(f"{at}: endpoint declared singleton")
            edges.add((a,b))
            certainty = choice(rel["certainty"], ["attested","proposed"], at)
            if certainty == "attested":
                for k in (a,b):
                    if k in partners:
                        raise RecordError(f"{at}: {k} already has an attested conjugate")
                    partners[k] = (a,b)
            relations.append(dict(id=f"R{i}", ends=[a,b], certainty=certainty, sources=citations(rel, at)))
        for rel in relations:
            if rel["certainty"] == "proposed" and any(k in partners for k in rel["ends"]):
                raise RecordError(f"{name} {rel['id']}: proposal conflicts with attested conjugacy")
        for k in partners:
            materials[k]["form"] = "bifolium"
        surviving = [p for p in position_order if materials[p]["status"] != "missing"]
        openings = [dict(left=a, right=b, between=position_order[int(a):int(b)-1])
                    for a, b in zip(surviving, surviving[1:])]
        quires.append(dict(id=name, materials=list(materials.values()), relations=relations, openings=openings))
    return dict(version=1, object=doc["object"], sources=doc["sources"], quires=quires)

