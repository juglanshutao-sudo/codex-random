import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from engine import evaluate, read_corpus, train
from reproduce import check_data
from tagger import main, load_model

class FileIO(unittest.TestCase):
    def test_official_source(self):
        check_data()

    def test_train_load_worksheet_export_and_retrain(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            corpus = root/"seed.conllu"
            corpus.write_text("1\ti\t_\tPRON\t_\t_\t_\t_\t_\t_\n2\tfly\t_\tVERB\t_\t_\t_\t_\t_\t_\n")
            model = root/"m.json.gz"
            text = root/"input"
            text.write_text("we fly\n")
            sheet, output = root/"sheet", root/"reviewed.conllu"
            with redirect_stdout(StringIO()):
                main(["train",str(corpus),"-o",str(model)])
            self.assertEqual(load_model(model)["labels"],["PRON","VERB"])
            main(["tag",str(model),str(text),"-o",str(sheet)])
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                main(["review",str(model),str(text),str(sheet),"-o",str(output)])
            self.assertFalse(output.exists())
            main(["review",str(model),str(text),str(sheet),"--accept-rest","-o",str(output)])
            samples = read_corpus(output)
            self.assertEqual(samples[0][0],["we","fly"])
            with self.assertRaisesRegex(ValueError,"no independent"):
                evaluate(train(samples),samples)

    def test_no_oov_denominator(self):
        model = train([(["a","b"],["NOUN","VERB"])])
        row = evaluate(model,[(["b","a"],["VERB","NOUN"])])["oov"]
        self.assertIsNone(row["model_accuracy"])
