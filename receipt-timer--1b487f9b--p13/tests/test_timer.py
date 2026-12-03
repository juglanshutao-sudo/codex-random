import json
import random
import unittest
from decimal import Decimal as D, getcontext, ROUND_CEILING
from pathlib import Path

from timer import Simulation, validate, contrast

ROOT = Path(__file__).resolve().parents[1]


def sim(events, end, **opts):
    return Simulation(dict(events=events, end_ms=end, **opts), "rfc6298").run()


class Protocol(unittest.TestCase):
    def test_first_differing_copy_and_receiver_provenance(self):
        doc = json.loads((ROOT/"examples/ferry.json").read_text())
        out = contrast(doc, "rfc6298", "fixed")
        self.assertTrue(out["route_provenance"])
        self.assertIsNotNone(out["first_event_or_timer_difference"])
        self.assertNotEqual(*(p["first_different_retransmit"] for p in out["paths"]))
        for path in out["paths"]:
            witness = path["first_different_retransmit"]
            for event in path["observations"]:
                self.assertEqual((event["origin_seq"], event["origin_attempt"]),
                                 (witness["seq"], witness["attempt"]))
                self.assertGreater(event["t_ms"],witness["t_ms"])
        empty = contrast({"end_ms":500,"events":[]},"rfc6298","fixed")
        self.assertIsNone(empty["first_event_or_timer_difference"])
        self.assertFalse(empty["route_provenance"])

    def test_new_sample_old_mean_used(self):
        result = sim([[0,"send",1],[600,"ack",1],[700,"send",2],[1000,"ack",2]], 2500)
        last = result["trace"][-1]
        self.assertEqual((last["srtt_ms"], last["rttvar_ms"], last["rto_ms"]), ("1125/2","300",1763))
        self.assertIsNone(last["deadline_ms"])

    def test_ack_at_deadline_and_old_alarms(self):
        result = sim([[0,"send",1],[100,"send",2],[700,"ack",0],[1000,"ack",1],[2500,"ack",2]], 8000)
        rows = result["trace"]
        self.assertEqual([r["deadline_ms"] for r in rows], [1000,1000,1000,4000,None])
        self.assertEqual(result["summary"]["retransmissions"], 0)

    def test_mixed_ack_preserves_backoff_and_recovers(self):
        r = sim([[0,"send",1],[600,"ack",1],[700,"send",2],[1200,"send",3],
                 [2501,"ack",1],[2600,"ack",3],[2700,"send",4],[3000,"ack",4]], 4500)["trace"]
        self.assertEqual([(x["seq"], x["rto_ms"]) for x in r if x["event"]=="timeout"],[(2,3600)])
        a = next(x for x in r if x["seq"] == 3 and x["event"]=="ack")
        self.assertEqual((a["reason"],a["srtt_ms"],a["rto_ms"]),("karn-ambiguous","600",3600))
        self.assertEqual(r[-1]["rto_ms"],1763)
        self.assertEqual(a["resent_in_ack"],[2])
        self.assertEqual(a["oldest"],None)

    def test_cap_backoff_and_censoring(self):
        r = sim([[0,"send",1]],200000)
        self.assertEqual([x["t_ms"] for x in r["trace"] if x["event"]=="timeout"],
                         [1000,3000,7000,15000,31000,63000,123000,183000])
        self.assertEqual(r["trace"][-1]["deadline_ms"],243000)
        self.assertEqual((r["summary"]["pending"],r["summary"]["outstanding_ms"]),(1,200000))

    def test_stale_after_gap_and_same_time_sends(self):
        r = sim([[0,"send",1],[0,"send",2],[40,"ack",2],[50,"ack",1]],1000)["trace"]
        self.assertEqual(r[-2]["sample_seq"],2)
        self.assertEqual((r[-1]["reason"],r[-1]["generation"]),("stale-ack",2))

    def test_receiver_ack_loss_and_cached_data(self):
        d = sim([[0,"send",1],[0,"send",2]],5000,
                routes={"1":[[100,None],[15,5]],"2":[[20,10]]})
        s = d["summary"]
        self.assertEqual((s["acked"],s["outstanding_ms"],s["retransmitted_after_received"]),(2,1020,1))
        self.assertTrue(any(r["reason"]=="receiver-duplicate" for r in d["trace"]))

    def test_fixed_and_unsafe_controls(self):
        doc = json.loads((ROOT/"examples/ferry.json").read_text())
        modes = [Simulation(doc,m).run() for m in ("rfc6298","fixed","ambiguous")]
        self.assertTrue(all(r["rto_ms"]==1000 for r in modes[1]["trace"]))
        samples = [r for r in modes[2]["trace"] if r["reason"]=="unsafe-last-transmission"]
        self.assertTrue(samples)
        self.assertGreater(modes[1]["summary"]["retransmitted_after_received"],0)
        self.assertNotEqual(modes[0]["summary"]["outstanding_ms"],modes[2]["summary"]["outstanding_ms"])

    def test_decimal_oracle_quiet_link(self):
        getcontext().prec = 200
        rng = random.Random(314159)
        events, expected = [], []
        s = v = None
        for i in range(1,71):
            t = i * 1100
            sample = rng.randint(1,990)
            events.extend([[t,"send",i],[t+sample,"ack",i]])
            if s is None:
                s,v = D(sample),D(sample)/2
            else:
                v,s = D(".75")*v+D(".25")*abs(s-D(sample)),D(".875")*s+D(".125")*D(sample)
            raw = s + max(D(100), 4*v)
            expected.append(max(1000,int(raw.to_integral_value(rounding=ROUND_CEILING))))
        r = sim(events,80000,granularity_ms=100)
        self.assertEqual([x["rto_ms"] for x in r["trace"] if x["event"]=="ack"],expected)

    def test_minimum_and_granularity(self):
        r = sim([[0,"send",1],[10,"ack",1]],10,granularity_ms=1000)
        self.assertEqual(r["trace"][-1]["rto_ms"],1010)
        self.assertEqual(sim([[0,"send",1],[10,"ack",1]],10)["trace"][-1]["rto_ms"],1000)

    def test_input_contract(self):
        for d in [dict(end_ms=30,events=[[5,"ack",1],[5,"send",1]]),
                  dict(end_ms=2,events=[[0,"send",2]]),
                  dict(end_ms=30,events=[[True,"send",1]]),
                  dict(end_ms=30,events=[[0,"send",1]],routes={"1":[]}),
                  dict(end_ms=30,events=[[0,"send",1]],routes={"1":[[0,1]]}),
                  dict(end_ms=30,events=[[0,"send",1],[3,"ack",1]],routes={"1":[None]})]:
            with self.subTest(d=d),self.assertRaises(ValueError):
                validate(d)
        self.assertEqual(sim([],0)["trace"],[])
