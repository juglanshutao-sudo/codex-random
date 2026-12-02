import copy
import random
import unittest

from syntax import InputError, parse
from unifytrace import render, run
from verify import Invalid, check, classes


class UnifyTest(unittest.TestCase):
    def checked(self, source, expected):
        result = run(source)
        self.assertEqual(result["status"], expected)
        check(source, result)
        return result

    def test_composition(self):
        out = self.checked("?x=f(?y,?y)\n?y=g(?z)\n?z=a", "solved")
        self.assertEqual(set(out["bindings"]), {"?x", "?y", "?z"})
        self.assertEqual(len(out["nodes"]), 3)

    def test_identities(self):
        for source in ("", "# hi", "?x=?x", "f()=f", "?x=?y\n?y=?x"):
            self.checked(source, "solved")

    def test_clashes(self):
        for source in ("?a=f(?a)", "?x=?y\n?y=f(?x)", "f(a)=f(b)", "f(a)=f(a,a)"):
            self.checked(source, "conflict")

    def test_bad_input(self):
        for s in ("f(a,)=x", "?x(a)=a", "a=b=c", "a=", "f(=f", "a$=b", "x"):
            with self.assertRaisesRegex(InputError, r"line 1, column"):
                parse(s)

    def test_overspecialization(self):
        src = "?x=?y"
        result = run(src)
        result.update(nodes=[{"name": "ground", "args": []}], bindings={"?x": 0, "?y": 0})
        with self.assertRaisesRegex(Invalid, "overspecializes"):
            check(src, result)

    def test_digest_and_cyclic_dag(self):
        doc = run("?x=f(?y)")
        with self.assertRaisesRegex(Invalid, "digest"):
            check("?x=f(?z)", doc)
        doc["nodes"][0]["args"] = [0]
        with self.assertRaisesRegex(Invalid, "earlier"):
            check("?x=f(?y)", doc)

    def test_derivation_mutations(self):
        source = "f(?x,?x) = f(a,b)"
        cert = self.checked(source, "conflict")
        for key, value in [("derivation", []), ("path", [9999]), ("terms", list(reversed(cert["terms"]))),
                           ("positions", {"left": {"column": 500}, "right": {"column": 501}})]:
            with self.subTest(key=key), self.assertRaises(Invalid):
                check(source, dict(cert, **{key: value}))
        altered = copy.deepcopy(cert)
        altered["nodes"][cert["terms"][0]]["name"] = "unrelated"
        with self.assertRaisesRegex(Invalid, "derivation"):
            check(source, altered)

    def test_oriented_occurs(self):
        cert = self.checked("g(f(?x))=?x", "conflict")
        self.assertEqual([cert["nodes"][i]["name"] for i in cert["terms"]], ["g", "?x"])

    def test_independent_agreement(self):
        rng = random.Random(512)
        def term(d):
            if d == 0 or rng.randrange(4) < 3:
                return rng.choice(["a", "b", "?x", "?y", "?z"])
            return rng.choice(["f", "g"]) + "(" + ",".join(term(d-1) for _ in range(rng.randint(1, 2))) + ")"
        for _ in range(350):
            s = "\n".join(term(3) + "=" + term(3) for _ in range(rng.randrange(7)))
            arena, eq = parse(s)
            variables = {n for n in range(len(arena.nodes)) if arena.variable(n)}
            expected = "conflict" if classes(arena, eq, variables) is None else "solved"
            self.checked(s, expected)

    def test_minimal_source(self):
        text = "?unrelated=alpha\n?x=f(?a)\n?other=g(?a)\n?r=ok\n?x=g(?b)"
        cert = self.checked(text, "conflict")
        self.assertEqual(cert["core_lines"], [2, 5])
        bad = dict(cert, core_lines=[1, 2, 5])
        with self.assertRaisesRegex(Invalid, "redundant"):
            check(text, bad)
        self.assertIn("f(?a) = g(?b)", render(text, cert))

    def test_source_anchor_after_expansion(self):
        source = "?x=f(g(a))\n?y=f(g(b))\n   ?x = ?y"
        cert = self.checked(source, "conflict")
        self.assertEqual(cert["path"], [1, 1])
        self.assertEqual(cert["positions"], {"left": {"column": 4, "source_path": []},
                                             "right": {"column": 9, "source_path": []}})

    def test_source_digest_uses_original_newlines(self):
        import hashlib
        source = "?x = red\r\n?y = blue\r\n"
        result = self.checked(source, "solved")
        self.assertEqual(result["source_sha256"], hashlib.sha256(source.encode()).hexdigest())
        with self.assertRaisesRegex(Invalid, "digest"):
            check(source.replace("\r", ""), result)

    def test_doubling(self):
        s = "\n".join(f"?x{i}=f(?x{i+1},?x{i+1})" for i in range(90))
        out = self.checked(s, "solved")
        self.assertEqual(len(out["nodes"]), 91)


if __name__ == "__main__":
    unittest.main()
