"""V0. Directly test the hypothesis on an original row and a counterexample."""
import json

def probe(row):
    halves = [set(row[:6]), set(row[6:])]
    result = {}
    for sign, direct, reverse in [(1, "P", "R"), (-1, "I", "RI")]:
        for index in range(12):
            forward = [(index + sign * (pc - row[0])) % 12 for pc in row]
            for label, candidate in [(direct, forward), (reverse, forward[::-1])]:
                if all(half | set(candidate[k:k + 6]) == set(range(12))
                       for half, k in zip(halves, [0, 6])):
                    result[label + str(index)] = candidate
    return result

if __name__ == "__main__":
    rows = [[2,5,1,3,0,4,8,11,7,10,6,9], [7,5,2,8,9,6,11,3,4,0,1,10]]
    for row in rows:
        print(json.dumps({"row":row, "complements":probe(row)}))
    assert probe(rows[0])["P8"] != rows[0][::-1]
    assert probe(rows[0])["R2"] == rows[0][::-1]
    assert list(probe(rows[1])) == ["R7"]
