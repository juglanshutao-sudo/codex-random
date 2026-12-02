import json
from model import Scorer, decode, train

docs = [{"id":"a","author":"A","paragraphs":["mark each line. mark each grid. tick each box."]},
        {"id":"b","author":"B","paragraphs":["why was the moon so blue? oh, how blue was the moon?"]}]
rows = [Scorer(train(docs)).row(p) for p in ["mark the grid. tick each box.", "oh?",
                                             "mark each line.", "why was the moon so blue?", "how blue?"]]
paths = {str(p):decode(rows,p) for p in [0,6,10000]}
assert paths["0"][0] == "A" and paths["6"][-1] == "B"
assert len(set(paths["10000"])) == 1
print(json.dumps({"input":"original two-voice toy fixture","paths_by_penalty":paths,
                  "unseen_character_loglik":Scorer(train(docs)).row("雪")}, indent=2))
