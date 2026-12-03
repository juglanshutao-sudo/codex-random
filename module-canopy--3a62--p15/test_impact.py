import copy
import itertools
import json
import unittest
from canopy import Graph, InputError
from evidence.oracle import family
from impact import compare, apply_report, normalized_graph
from test_canopy import example, graph_data


def oracle_nodes(data):
    modules,strong = family(data)
    edges=set(map(frozenset,data["edges"]))
    result={}
    for group in strong:
        if len(group)==1:
            result[group]={"kind":"leaf"}
            continue
        proper=[m for m in strong if m < group]
        children=sorted([sorted(m) for m in proper if not any(m < n for n in proper)])
        pairs=[[i,j] for i,j in itertools.combinations(range(len(children)),2)
               if all(frozenset((a,b)) in edges for a,b in itertools.product(children[i],children[j]))]
        kind="prime"
        if not pairs:
            kind="parallel"
        elif len(pairs)==len(children)*(len(children)-1)//2:
            kind="series"
        result[group]={"kind":kind,"children":children,"edges":pairs}
    return modules,result


class ImpactTests(unittest.TestCase):
    def test_every_four_vertex_single_edge_edit(self):
        pairs=list(itertools.combinations(range(4),2))
        graphs=[graph_data(4,[p for j,p in enumerate(pairs) if code & (1<<j)]) for code in range(64)]
        truths=[oracle_nodes(d) for d in graphs]
        for code,old in enumerate(graphs):
            for i,pair in enumerate(pairs):
                other=code^(1<<i)
                new=graphs[other]
                a,b=truths[code][1],truths[other][1]
                report=compare(old,new)
                self.assertEqual(report["removed_edges"]+report["added_edges"],[list(map(str,pair))])
                self.assertEqual({frozenset(x["members"]):(x["before"],x["after"]) for x in report["changed"]},
                                 {m:(a[m],b[m]) for m in a.keys() & b.keys() if a[m]!=b[m]})
                for key,orig,dest,truth in (("lost",a,b,truths[other][0]),("gained",b,a,truths[code][0])):
                    self.assertEqual({frozenset(r["members"]):r["node"] for r in report[key]},
                                     {m:orig[m] for m in orig.keys()-dest.keys()})
                    for row in report[key]:
                        group=frozenset(row["members"])
                        witness=row["in_other_graph"]
                        if group in truth:
                            cross=frozenset(witness["overlapping_module"])
                            self.assertTrue(cross in truth and cross & group and cross-group and group-cross)
                        else:
                            check_graph=new if key=="lost" else old
                            ed=set(map(frozenset,check_graph["edges"]))
                            x,y,z=(witness[k] for k in ("splitter","adjacent","nonadjacent"))
                            self.assertTrue(x not in group and y in group and z in group)
                            self.assertIn(frozenset((x,y)),ed)
                            self.assertNotIn(frozenset((x,z)),ed)
                self.assertEqual(apply_report(old,report),normalized_graph(new))
                self.assertEqual(apply_report(new,report,True),normalized_graph(old))

    def test_multi_edit_and_reordering(self):
        graph=example("courtyard")
        reordered={"vertices":graph["vertices"][::-1],"edges":[e[::-1] for e in graph["edges"][::-1]]}
        empty=compare(Graph(graph).decompose(),reordered)
        self.assertTrue(all(not empty[k] for k in ("gained","lost","changed","added_edges","removed_edges")))
        h=copy.deepcopy(graph)
        removed=[h["edges"].pop(0),h["edges"].pop(-1)]
        h["edges"] += [["东","北一"],["东","北二"]]
        report=compare(graph,h)
        self.assertEqual(len(report["added_edges"]),2)
        self.assertEqual(len(report["removed_edges"]),2)
        self.assertEqual(set(map(frozenset,removed)),set(map(frozenset,report["removed_edges"])))
        self.assertEqual(apply_report(h,report,True),normalized_graph(graph))

    def test_false_witness_rejected(self):
        g,h=example("square"),example("path4")
        report=compare(g,h)
        self.assertEqual(report,example("square-to-path.impact"))
        report["lost"][0]["in_other_graph"]["splitter"]="1"
        with self.assertRaisesRegex(InputError,"witness"):
            apply_report(g,report)
        with self.assertRaisesRegex(InputError,"fingerprint"):
            apply_report(h,report)
        with self.assertRaisesRegex(InputError,"same vertex"):
            compare(g,graph_data(3,[]))
