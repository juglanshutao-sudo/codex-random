import copy
import unittest

from margin_anchor import compare, decision_for, replay_decisions


def note(key, start=0):
    return {"type":"Annotation","id":"urn:demo:"+key,"body":{"value":key},
            "target":{"source":"urn:old","selector":{"type":"TextPositionSelector","start":start,"end":start+3}}}


def trial(annotations=None, old="ink", new="ink/ink", limit=10):
    import hashlib
    def info(name,text):
        return {"source":"urn:"+name,"sha256":hashlib.sha256(text.encode()).hexdigest(),
                "logical_codepoints":len(text),"bytes":len(text.encode())}
    return compare(annotations if annotations is not None else [note("a")],old,new,
                   info("old",old),info("new",new),limit)


class EditorialDecisions(unittest.TestCase):
    def test_chosen_occurrence_and_context(self):
        bundle=trial()
        original=copy.deepcopy(bundle)
        receipt=decision_for(bundle,0,4,"Historical editor","Second occurrence relates to the note.")
        resolved=replay_decisions(bundle,"ink/ink",[receipt])
        self.assertEqual(original,bundle)
        self.assertEqual(resolved["summary"],{"editor-confirmed":1})
        self.assertEqual(resolved["review"][0]["automatic_status"],"ambiguous")
        self.assertEqual(resolved["review"][0]["editor_decision"],receipt)
        quote,position=resolved["page"]["items"][0]["target"]["selector"]
        self.assertEqual((quote["exact"],position["start"],position["end"]),("ink",4,7))

    def test_two_receipts_determinate_input_order(self):
        bundle=trial([note("a"),note("b")])
        a=decision_for(bundle,0,4,"E","second")
        b=decision_for(bundle,1,0,"E","first")
        self.assertEqual(replay_decisions(bundle,"ink/ink",[b,a]),replay_decisions(bundle,"ink/ink",[a,b]))
        with self.assertRaisesRegex(ValueError,"multiple decisions"):replay_decisions(bundle,"ink/ink",[a,a])

    def test_invalid_or_hidden_candidate(self):
        bundle=trial(limit=1)
        for at in [-1,2,4,True]:
            with self.subTest(at=at), self.assertRaises(ValueError):decision_for(bundle,0,at,"E","reason")
        for item in [-1,1,True]:
            with self.subTest(item=item), self.assertRaises(ValueError):decision_for(bundle,item,0,"E","why")
        for reviewer,reason in [(" ","reason"),("E","")]:
            with self.assertRaises(ValueError):decision_for(bundle,0,0,reviewer,reason)
        for new in ("ink","paper"):
            with self.assertRaises(ValueError):decision_for(trial(new=new),0,0,"E","why")

    def test_stale_or_changed_decision(self):
        bundle=trial()
        receipt=decision_for(bundle,0,4,"E","second")
        for alternate in (trial(new="ink/ink!"),trial(old="ink "),trial([note("different-body")])):
            with self.subTest(alternate=alternate),self.assertRaisesRegex(ValueError,"comparison"):
                replay_decisions(alternate,"ink/ink",[receipt])
        modified=copy.deepcopy(receipt)
        modified["reason"]="different"
        with self.assertRaises(ValueError):replay_decisions(bundle,"ink/ink",[modified])
