import unittest
from canopy_core import Graph, InputError, expand
from evidence.scaling import fixtures, scale_summary
from impact import compare, apply_report, normalized_graph


class ScalingTests(unittest.TestCase):
    def test_structural_boundary_and_shapes(self):
        known={"path-17":(18,1),"path-64":(65,1),"path-128":(129,1),"cycle-128":(129,1),
               "bipartite-64-64":(131,2),"alternating-depth-127":(255,127)}
        for name,data in fixtures():
            with self.subTest(name=name):
                g=Graph(data)
                certificate=g.decompose()
                self.assertEqual(expand(certificate),data)
                if name in known:
                    self.assertEqual(scale_summary(certificate["root"]),known[name])
                with self.assertRaisesRegex(InputError,"at most 16"):
                    g.decompose("exact")
                if name=="bipartite-64-64":
                    self.assertEqual(g.query(data["vertices"][:64])["status"],"strong")
                    self.assertEqual(g.query(data["vertices"][:63])["status"],"weak")

    def test_large_inner_edit_leaves_prime_root_unchanged(self):
        data=dict(fixtures())["nested-cycle-78"]
        graph=Graph(data)
        tree=graph.decompose()
        v,w=data["vertices"][-3:-1]
        edge=[v,w]
        self.assertIn(edge,data["edges"])
        new={"vertices":data["vertices"],"edges":[p for p in data["edges"] if p!=edge]}
        report=compare(tree,new)
        self.assertTrue(report["gained"])
        self.assertTrue(report["changed"])
        self.assertNotIn(data["vertices"],[x["members"] for x in report["changed"]])
        self.assertEqual(report["removed_edges"],[edge])
        self.assertEqual(apply_report(new,report,True),normalized_graph(data))
