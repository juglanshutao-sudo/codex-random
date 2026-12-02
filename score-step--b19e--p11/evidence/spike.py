from math import exp

def enumerate_paths(score, take):
    if not score and not take:
        yield 0, ""
    if score and take:
        for c, p in enumerate_paths(score[1:], take[1:]):
            yield c + int(score[0] != take[0]), "M"+p
    if score:
        for c, p in enumerate_paths(score[1:],take):
            yield c + 1, "D"+p
    if take:
        for c, p in enumerate_paths(score,take[1:]):
            yield c + 1, "I"+p

for score,take in [([60,60],[60]), ([60,62,64],[60,64]), ([60],[61])]:
    paths=sorted(enumerate_paths(score,take))
    print(score, take, "optima", [p for c,p in paths if c==paths[0][0]], "total", len(paths))
