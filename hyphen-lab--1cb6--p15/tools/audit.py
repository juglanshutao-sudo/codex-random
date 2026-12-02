"""Audit the split, classification errors, and (optional) native TeX agreement."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hyphen_model import DEFAULT_MODEL, corpus, fold, guess, marked_word, measure, restore
from tex_patterns import PlainPatterns


def leakage(words):
    training_words, testing_words = set(), set()
    for w in words:
        for i in range(1,len(w)):
            digest = sha256(f"{w}/{i}".encode()).hexdigest()
            target = training_words if int(digest[:8],16)%5 else testing_words
            target.add(w)
    train = {w for w in words if fold(w) == "train"}
    test = {w for w in words if fold(w) == "test"}
    return {"naive_boundary_split": {"test_words":len(testing_words),
                                     "test_words_also_in_train":len(training_words & testing_words)},
            "used_group_split": {"test_words":len(test),"training_words":len(train),
                                 "test_words_also_in_train":len(train & test),
                                 "matching_5_char_groups":len({w[:5] for w in train} & {w[:5] for w in test})}}


def native(words, tex, font):
    with TemporaryDirectory() as directory:
        path = Path(directory)
        src = [r"\font\tenrm=" + font, r"\lefthyphenmin=1 \righthyphenmin=1"]
        src.extend(r"\showhyphens{" + word + "}" for word in words)
        (path/"compare.tex").write_text("\n".join(src+[r"\bye"]),encoding="ascii")
        result = subprocess.run(["tex","-interaction=nonstopmode","compare.tex"],
                                cwd=path,capture_output=True,check=True)
        log = (path/"compare.log").read_text(encoding="latin1")
        observed = re.findall(r"\[\] \\tenrm ([^\n]+)",log)
        if len(observed)!=len(words):
            raise ValueError("TeX 输出缺少词条")
        errors = []
        for word, actual in zip(words,observed):
            prediction = marked_word(word,tex.positions(word))
            if prediction != actual.strip():
                errors.append({"word":word,"plain_tex_engine":actual.strip(),"pattern_reader":prediction})
        return {"engine":result.stdout.decode("latin1").splitlines()[0],
                "words":len(words),"matched":len(words)-len(errors),"differences":errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-tex", action="store_true")
    args = parser.parse_args()
    words = corpus()
    model = restore(DEFAULT_MODEL)
    tex = PlainPatterns()
    dev = {w:p for w,p in words.items() if fold(w)=="dev"}
    report = {"split_audit": leakage(words), "development": {}}
    for name, predict in (("model", lambda w:guess(model,w)),
                          ("agree", lambda w:guess(model,w) & tex.positions(w))):
        report["development"][name] = {k:v for k,v in measure(dev, predict).items() if k!="errors"}
    if args.native_tex:
        report["native_tex"] = {font:native(sorted(words),tex,font) for font in ("cmr10","cmtt10")}
    print(json.dumps(report,indent=2))
