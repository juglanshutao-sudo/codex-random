import unittest

from chorus import ProjectionError, project


class ProjectionDiagnostics(unittest.TestCase):
    def test_state_names_and_colon_spacing(self):
        for name in ("stage", "start", "roles"):
            for gap in ("", " ", "\t"):
                with self.subTest(state=name, gap=gap):
                    machines = project(f"roles A B\nstart {name}\n{name}{gap}: A -> B {{ ok: end }}")
                    self.assertEqual(machines["A"]["states"][0]["on"], {"ok": 1})

    def test_genuine_declaration_and_reserved_target_errors(self):
        for source, line in [("roles A B\nroles A B", 2), ("roles A B\nstart end\nstart end", 3),
                             ("roles A B\nstart end\nend : goto end", 3)]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ProjectionError, f"line {line}"):
                    project(source)

    def test_cycle_witness_identifies_the_closed_walk(self):
        source = """roles A B C
start split
split: A -> B { loop: spin, exit: live }
spin: A -> B { again: back }
back: goto spin
live: B -> C { go: end }"""
        with self.assertRaises(ProjectionError) as failure:
            project(source)
        self.assertIn("silent cycle spin (line 4) -> back (line 5) -> spin (line 4)", str(failure.exception))
        self.assertIn("live (line 6)", str(failure.exception))

    def test_explicit_end_has_its_own_source(self):
        source = "roles A B C\nstart s\ns: A -> B { quit: end, work: next }\nnext: B -> C { go: end }"
        with self.assertRaises(ProjectionError) as failure:
            project(source)
        self.assertIn("explicit end from s (line 3)", str(failure.exception))
        self.assertNotIn("silent cycle", str(failure.exception))
