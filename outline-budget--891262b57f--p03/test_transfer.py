import csv
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

import numpy as np
import transfer


ROOT=Path(__file__).parent


class TransferChecks(unittest.TestCase):
    def test_cameras_keep_pairs_orthogonal_and_eval_disjoint(self):
        held=np.asarray(transfer.s.cameras()[6:])
        for cameras in transfer.camera_frames().values():
            np.testing.assert_allclose(cameras[::2],-cameras[1::2],atol=1e-14)
            np.testing.assert_allclose(cameras[::2]@cameras[::2].T,np.eye(3),atol=1e-14)
            self.assertLess((cameras@held.T).max(),1-1e-10)

    def test_jaccard_set_interpretation(self):
        self.assertEqual(transfer.jaccard([],[]),1.)
        self.assertEqual(transfer.jaccard([1,8,3],[3,1,8]),1.)
        self.assertEqual(transfer.jaccard([1,8,3],[4,8,3]),.5)

    def test_canonical_transfer_replays_registered_evidence(self):
        frozen=ROOT/"evidence"; extra=ROOT/"transfer-evidence"
        with (frozen/"meshes.csv").open() as stream:
            rows={r["mesh"]:r for r in csv.DictReader(stream) if r["method"]=="silhouette" and r["pixels"]=="192"}
        with (extra/"meshes.csv").open() as stream:
            rotated=list(csv.DictReader(stream))
        self.assertEqual(len(rotated),36)
        with ZipFile(frozen/"geometry.zip") as z, ZipFile(extra/"rotated-models.zip") as r:
            self.assertEqual(len(r.namelist()),36)
            for rec in rotated:
                self.assertEqual(rec["reverse_order_same"],"1")
                self.assertEqual(rec["actual_faces"],rows[rec["mesh"]]["actual_faces"])
                if rec["frame"]=="canonical":
                    ref=rows[rec["mesh"]]
                    self.assertEqual(float(ref["held_out"]),float(rec["held_px"]))
                    self.assertEqual(float(ref["surface"]),float(rec["surface"]))
                    self.assertEqual(z.read(rec["mesh"]+"/silhouette.obj"),r.read(rec["mesh"]+"/canonical.obj"))
        with (extra/"views.csv").open() as stream:
            views=list(csv.DictReader(stream))
        self.assertEqual(len(views),864)
        stated=json.loads((extra/"result.json").read_text())
        for record in stated:
            sub=[v for v in views if v["frame"]==record["frame"]]
            held=np.mean([float(v["p95_px"]) for v in sub])
            control=np.mean([float(v["free_p95_px"]) for v in sub])
            self.assertAlmostEqual(1-held/control,record["gain"],places=12)
