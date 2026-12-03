import unittest

from dep5atlas import parse, pattern_impact, trace


class SinglePatternImpact(unittest.TestCase):
    def test_compare_with_deleting_occurrence_in_real_declaration(self):
        declarations = [("shared f", "A"), ("*s s* never?", "B"), ("last*", "C")]
        paths = ["f", "shared", "ss", "tops", "lasts", "soup", "other"]
        def materialize(groups):
            head = "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/"
            return parse(head + "".join(f"\n\nFiles: {p}\nCopyright: {name}\nLicense: ISC" for p, name in groups if p))
        rules = materialize(declarations)
        for position in range(3):
            tokens = declarations[1][0].split()
            del tokens[position]
            after = materialize([declarations[0], (" ".join(tokens), "B"), declarations[2]])
            report = pattern_impact(paths, rules, 2, position+1)
            for row in report["paths"]:
                self.assertEqual(row["after"], trace(row["path"], after)["winner"] if row["after"] is None
                                 else rules[trace(row["path"], after)["winner"]["id"]-1].describe())
                self.assertEqual(row["before"], trace(row["path"], rules)["winner"])
            self.assertEqual(report["matched"], sum(report["counts"].values()))
        self.assertEqual(pattern_impact(paths,rules,2,1)["counts"],
                         dict(later_winner=1, same_paragraph=1, reassigned=0, uncovered=1))
        self.assertEqual(pattern_impact(paths,rules,2,2)["counts"]["reassigned"],1)
        self.assertEqual(pattern_impact(paths,rules,2,3)["matched"],0)
