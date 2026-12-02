import csv
import unittest
from engine import evaluate, predict, train
from workflow import apply_sheet, make_priority_sheet


class PriorityReview(unittest.TestCase):
    def setUp(self):
        self.model = train([(["show","flights"], ["VERB","NOUN"]), (["big","planes"], ["ADJ","NOUN"])])
        self.text = "show me flights\nbook new planes"

    def test_two_selected_tokens_and_four_pending(self):
        sheet = make_priority_sheet(self.model, self.text, 2)
        lines = sheet.splitlines()
        self.assertEqual(len(lines), 4)
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            apply_sheet(self.model, self.text, sheet, accept_rest=True)
        for i in (2, 3):
            fields = lines[i].split("\t")
            fields[4] = "INTJ" if i == 2 else fields[3]
            lines[i] = "\t".join(fields)
        edited = "\n".join(lines)
        out = apply_sheet(self.model, self.text, edited)
        self.assertEqual(out.count("Review=Pending"), 4)
        self.assertEqual(out.count("Review=Corrected"), 1)
        self.assertEqual(out.count("Review=Accepted"), 1)
        self.assertEqual(out.count("\t_\t_\t_\t_\t_\t_\t_\tSuggestedUPOS"), 4)
        self.assertEqual(apply_sheet(self.model, self.text, edited, True).count("Review=BatchAccepted"), 4)
        with self.assertRaises(ValueError):
            apply_sheet(self.model, self.text, "\n".join(lines[:-1]))

    def test_budget_matches_actual_worksheet_and_filtered_population(self):
        words = [s.split() for s in self.text.splitlines()]
        selected = list(csv.DictReader(make_priority_sheet(self.model,self.text,2).splitlines()[1:], delimiter="\t"))
        target = selected[1]
        gold = [[p["tag"] for p in predict(self.model, sent)] for sent in words]
        gold[int(target["sentence"])-1][int(target["token"])-1] = "INTJ"
        keys = {(int(r["sentence"])-1,int(r["token"])-1) for r in selected}
        rest = next((s,i) for s, sent in enumerate(words) for i in range(len(sent)) if (s,i) not in keys)
        gold[rest[0]][rest[1]] = "INTJ"
        samples = list(zip(words,gold))
        samples += [samples[0],(["SHOW","FLIGHTS"], ["VERB","NOUN"])]
        report = evaluate(self.model, samples, review_budget=2)["review_budget"]
        self.assertEqual((report["selected_tokens"], report["errors_captured"], report["errors_missed"]), (2,1,1))
        self.assertEqual(report["error_recall"],.5)
