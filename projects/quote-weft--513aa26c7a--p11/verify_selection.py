"""Editorial workflow: compare two W slots, print the chosen one, reopen it."""
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from verify import read_paper, run
from weft import search


def main():
    draft=Path("examples/workshop.json")
    options=run("solve",draft,"--unlock","B","--show",2)
    first,second=options["candidates"]
    assert options["count_exact"] and options["count"]==2
    assert not first["changes_from_first"]
    assert second["changes_from_first"]=={
        "B":{"from":"WEATHER","to":"WEIGHTS","clue":"What a scale compares."},
        "C":{"from":"WEIGHTS","to":"WEATHER","clue":"It changes with the wind."}}
    assert first["selection"]!=second["selection"]
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        evidence=[]
        for choice in (first,second):
            dest=base/str(choice["rank"])
            result=run("make",draft,dest,"--unlock","B","--choose",choice["selection"])
            assert result["answers"]==choice["answers"] and result["selected_rank"]==choice["rank"]
            assert result["revision"]==choice["selection"].split(".")[1]
            assert run("check",dest/"edition.json")["revision"]==result["revision"]
            proof=read_paper(dest)
            run("export",dest/"edition.json",base/"copies"/dest.name)
            for file in dest.iterdir():
                assert file.read_bytes()==(base/"copies"/dest.name/file.name).read_bytes()
            evidence.append(proof)
        old=json.loads(draft.read_text())
        old["bank"]["WEIGHTS"]="Objects that give a barbell its load."
        edited=base/"edited.json"
        edited.write_text(json.dumps(old))
        stale=run("make",edited,base/"stale","--unlock","B","--choose",second["selection"],code=2)
        assert "no longer matches" in stale and not (base/"stale").exists()
        limited=run("make",draft,base/"partial","--unlock","B","--choose",second["selection"],"--budget",1,code=3)
        assert limited["status"]=="budget" and not (base/"partial").exists()
        invalid=run("make",draft,base/"bad","--choose","2",code=2)
        assert "selection token" in invalid and not (base/"bad").exists()

    # Six distinct A-initial anagrams all use the same letter stock. Each
    # permutation is an independently known answer sheet, with many shared states.
    words=["AABC","AACB","ABAC","ABCA","ACAB","ACBA"]
    many={"format":"weft-draft/1","title":"Comma press","quote":" ".join(words),
          "signature":"AAAAAA","bank":dict.fromkeys(words,"An anagram."),"locks":{}}
    ordered=list(permutations(sorted(words)))
    rendered=search(many,show=12)
    assert rendered["count_exact"] and rendered["count"]==len(ordered)==720
    assert [tuple(c["answers"]) for c in rendered["candidates"]]==ordered[:12]
    # At every state boundary, partial ranks must be a distinct prefix of the
    # real order, and materializing candidates must not consume extra states.
    partial_counts=[]
    for budget in range(1,rendered["states"]+1):
        partial=search(many,budget,show=12)
        shown=[tuple(c["answers"]) for c in partial["candidates"]]
        assert shown==ordered[:min(12,partial["count"])]
        assert partial["states"]<=budget
        partial_counts.append(partial["count"])
    assert sorted(partial_counts)==partial_counts
    print(json.dumps({"options":options,"reopened":evidence,"stale":stale,
                      "low_budget":limited["status"],"invalid_token":invalid,
                      "permutation_oracle":{"total":len(ordered),"shown":len(rendered["candidates"]),
                                            "states":rendered["states"],"counts_at_each_budget":partial_counts}},indent=2))


if __name__=="__main__":
    main()
