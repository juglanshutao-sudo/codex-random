"""Replayable single-word decisions tied to the exact model a reviewer used."""
import json
from hashlib import sha256
from engine import decode, digest, load, normalize
from storage import atomic_text

SCHEMA = "phoneme-post/correction-1"


def model_identity(blob):
    canonical = json.dumps(blob, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode()).hexdigest()


def decide(blob, word, *, candidate=None, phones=None, policy="add", note="", beam=24, top=3):
    if policy not in {"replace", "add"}:
        raise ValueError("expected an add or replace decision")
    word = normalize(word)
    result = decode(load(blob), word, beam, top)
    if (candidate is None) == (phones is None):
        raise ValueError("provide exactly one candidate rank or edited transcription")
    if candidate is not None:
        if not isinstance(candidate, int) or not 1 <= candidate <= len(result["candidates"]):
            raise ValueError("candidate rank is outside displayed candidates")
        accepted = result["candidates"][candidate-1]["phones"]
    else:
        accepted = phones
    if (not isinstance(accepted, list) or not 1 <= len(accepted) <= 2*len(word)
            or any(not isinstance(p,str) or not p or p.split() != [p] for p in accepted)):
        raise ValueError("accepted transcription must contain 1..2 × spelling length phoneme tokens")
    if not isinstance(note, str):
        raise ValueError("note must be text")
    return {"format": SCHEMA, "source_model": model_identity(blob),
            "source_corpus": blob["train_digest"], "word": word,
            "candidate_rank": candidate, "accepted": accepted, "policy": policy,
            "note": note, "beam": beam, "top": top, "observed": result}


def apply(blob, lexicon, documents, heldout, output):
    if digest(lexicon) != blob["train_digest"]:
        raise ValueError("base corpus does not match the source model")
    if set(lexicon) & set(heldout):
        raise ValueError("base corpus overlaps protected heldout")
    merged = {w: set(ps) for w, ps in lexicon.items()}
    seen = set()
    for doc in documents:
        if doc["format"] != SCHEMA or doc["source_model"] != model_identity(blob):
            raise ValueError("correction does not match source model")
        word, rank = normalize(doc["word"]), doc["candidate_rank"]
        if word in heldout:
            raise ValueError(f"corrected word is protected heldout: {word}")
        if word in seen:
            raise ValueError(f"multiple decisions for word {word!r} in one batch")
        seen.add(word)
        replay = decide(blob, word, candidate=rank, phones=doc["accepted"] if rank is None else None,
                        policy=doc["policy"], note=doc["note"], beam=doc["beam"], top=doc["top"])
        if doc != replay:
            raise ValueError(f"correction does not replay: {word}")
        if doc["policy"] == "replace":
            merged[word] = set()
        merged.setdefault(word, set()).add(tuple(doc["accepted"]))
    with atomic_text(output) as f:
        for word in sorted(merged):
            for p in sorted(merged[word]):
                f.write(word+"\t"+" ".join(p)+"\n")
    return {"decisions_applied": len(seen), "words": len(merged),
            "variants": sum(map(len,merged.values())), "output": str(output)}
