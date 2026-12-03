import copy
import json
import unittest
import xml.etree.ElementTree as E
from collections import Counter
from pathlib import Path
from courseproof import audit, read_xml, NS, LIMIT
from proof import verify
from report import report, peer_groups

HERE=Path(__file__).resolve().parent
DEMO=(HERE/"samples/pine-relay.xml").read_bytes()
PURPLE=(HERE/"samples/purple-relay.xml").read_bytes()

def mutate(operation, xml=DEMO):
    root=E.fromstring(xml)
    operation(root,root.find(NS+"RaceCourseData"))
    return E.tostring(root,encoding="utf-8")

def team(r,i):
    return r.findall(NS+"TeamCourseAssignment")[i]

def members(t):
    return t.findall(NS+"TeamMemberCourseAssignment")

def flat(d):
    return [t for g in d["groups"] for t in g["teams"]]

class RelayProof(unittest.TestCase):
    def test_real_purple(self):
        d=audit(PURPLE)
        self.assertEqual([r["courses"] for r in d["races"]],[19])
        self.assertEqual([len(g["teams"]) for g in d["groups"]],[60,4,8])
        self.assertEqual(Counter(t["status"] for t in flat(d)),{"baseline":3,"match":69})
        self.assertEqual(len({t["key"] for t in flat(d)}),72)

    def test_parallel_swap_replace(self):
        teams=flat(audit(DEMO))
        self.assertEqual([t["status"] for t in teams],["baseline","match","difference","match"])
        self.assertEqual([t["segments"] for t in teams],[18]*4)
        d=teams[2]["differences"]
        self.assertEqual([(e["from"],e["to"],e["delta"]) for e in d],[("31","42",1),("31","47",-1),("42","36",1),("47","36",-1)])
        self.assertEqual([x["leg"] for x in d[0]["team_hits"]],[1,3])
        self.assertEqual([x["leg"] for x in d[1]["reference_hits"]],[3])

    def test_reverse_loop_multiplicity(self):
        def change(_,r):
            c=r.findall(NS+"Course")[0]
            ctrls=c.findall(NS+"CourseControl")
            ctrls[3][0].text="31"
            c.insert(list(c).index(ctrls[4]),copy.deepcopy(ctrls[2]))
        d=flat(audit(mutate(change)))[2]["differences"]
        edge=next(e for e in d if e["from"]=="31" and e["to"]=="42")
        self.assertEqual([edge["expected"],edge["actual"]],[2,4])
        self.assertTrue(any(e["from"]=="42" and e["to"]=="31" for e in d))

    def test_different_races(self):
        def change(root,r):
            second=copy.deepcopy(r)
            second.set("raceNumber","2")
            members(team(second,1))[0].find(NS+"CourseName").text="不存在"
            root.append(second)
        d=audit(mutate(change))
        self.assertEqual(set(g["race"] for g in d["groups"]),{1,2})
        self.assertEqual(next(t for t in flat(d) if t["key"]=="R2T2")["status"],"incomplete")

    def test_ambiguous_course_reference(self):
        def change(_,r):
            c=copy.deepcopy(r.find(NS+"Course"))
            c.find(NS+"CourseFamily").text="另一族"
            r.append(c)
            m=members(team(r,0))[0]
            m.remove(m.find(NS+"CourseFamily"))
        t=flat(audit(mutate(change)))[0]
        self.assertIn("命中 2 条"," ".join(t["errors"]))

    def test_missing_duplicate_leg_or_partial_team(self):
        for action in ("duplicate","gap","missing"):
            def change(_,r):
                m=members(team(r,0))
                if action=="duplicate": m[2].find(NS+"LegOrder").text="1"
                if action=="gap": m[-1].find(NS+"Leg").text="6"
                if action=="missing": team(r,0).remove(m[2])
            d=audit(mutate(change))
            self.assertEqual(next(t for t in flat(d) if t["key"]=="R1T1")["status"],"incomplete")

    def test_parallel_or_class_splits(self):
        for mode in ("shape","class"):
            def change(_,r):
                t=team(r,1)
                if mode=="shape": t.remove(members(t)[2])
                else: t.find(NS+"ClassName").text="女子组"
            with self.assertRaisesRegex(ValueError,"并行人数不一致"):
                audit(mutate(change),["R1T1","R1T2"])
    def test_ambiguous_punch_and_score(self):
        for mode in ["random","alternate","score","unknown"]:
            def change(_,r):
                c=r.find(NS+"Course").findall(NS+"CourseControl")[1]
                if mode=="random": c.set("randomOrder","true")
                elif mode=="alternate": E.SubElement(c,NS+"Control").text="42"
                elif mode=="score": E.SubElement(c,NS+"Score").text="10"
                else: c.find(NS+"Control").text="???"
            self.assertEqual(flat(audit(mutate(change)))[0]["status"],"incomplete")

    def test_duplicate_bibs_within_group(self):
        def change(_,r):
            team(r,1).find(NS+"BibNumber").text="101"
        d=flat(audit(mutate(change)))
        self.assertEqual([d[i]["status"] for i in (0,1)],["incomplete"]*2)

    def test_operator_base(self):
        d=audit(DEMO,["R1T3","R1T4"],"R1T3")
        self.assertEqual(d["groups"][0]["base"],"R1T3")
        e=flat(d)[1]["differences"][0]
        self.assertEqual((e["expected"],e["actual"],e["delta"]),(2,1,-1))
        for selected,base in [(["R1T1"],"R1T2"),(["Z"],None),(["R1T1","R1T1"],None)]:
            with self.assertRaises(ValueError): audit(DEMO,selected,base)

    def test_group_membership_survives_incomplete_reference(self):
        def duplicate_order(_, race):
            members(team(race, 1))[2].find(NS+"LegOrder").text = "1"
        raw = mutate(duplicate_order)
        for reference in ("R1T1", "R1T2"):
            group, = audit(raw, reference=reference)["groups"]
            self.assertEqual(peer_groups(group["teams"]), [["R1T1","R1T4"],["R1T3"]])
            if reference == "R1T2":
                self.assertTrue(all(t["status"] == "incomplete" for t in group["teams"]))
        single, = audit(raw, ["R1T1"])["groups"]
        self.assertEqual(peer_groups(single["teams"]), [["R1T1"]])
        self.assertEqual(single["teams"][0]["status"], "incomplete")
        bad, = audit(raw, ["R1T2"])["groups"]
        self.assertEqual(peer_groups(bad["teams"]), [])

    def test_replay(self):
        d=json.loads(json.dumps(audit(DEMO)))
        self.assertEqual(verify(DEMO,d),d)
        d["groups"][0]["teams"][2]["differences"][0]["team_hits"]=[]
        with self.assertRaisesRegex(ValueError,"复算不符"): verify(DEMO,d)
        with self.assertRaisesRegex(ValueError,"复算不符"): verify(DEMO+b" ",audit(DEMO))

    def test_bad_data(self):
        for data in [b"<x", b"<ResultList/>",b'<!DOCTYPE x><x/>',b'z'*(LIMIT+1),('<CourseData xmlns="'+NS[1:-1]+'" iofVersion="3.0"/>').encode()]:
            with self.assertRaises(ValueError): read_xml(data)

    def test_report_escaping(self):
        d=audit(DEMO)
        d["event"]="</script><img src=x>"
        self.assertNotIn("</script><img",report(d))

if __name__=="__main__": unittest.main()
