"""Black-box checks: all geometry and stencil assertions use reopened output."""
import collections
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "fixtures"


def obj(path):
    vertices, faces = [], []
    for line in path.read_text().splitlines():
        words = line.partition("#")[0].split()
        if words[:1] == ["v"]:
            vertices.append(tuple(map(float, words[1:])))
        if words[:1] == ["f"]:
            indices = [int(word.split("/")[0]) for word in words[1:]]
            faces.append(tuple(i if i > 0 else len(vertices) + i + 1 for i in indices))
    return vertices, faces


def oriented_edges(faces):
    edges = collections.defaultdict(list)
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            edges[tuple(sorted((a, b)))].append(a < b)
    return edges


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "quad_stencil.py"), *map(str, args)],
                                text=True, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def build(self, source, levels=1, boundary="smooth", name="build"):
        out = self.tmp / name
        self.cli("build", source, "--levels", levels, "--boundary", boundary, "--out", out)
        return out

    def test_square_boundary_oracle(self):
        for policy, first in [("smooth", (0.125, 0.125, 0)), ("corners", (0, 0, 0))]:
            out = self.build(FIX / "square.obj", boundary=policy, name=policy)
            vertices, faces = obj(out / "mesh.obj")
            self.assertEqual(vertices[0], first)
            self.assertEqual((len(vertices), len(faces)), (9, 4))
            self.assertTrue(all(len(face) == 4 for face in faces))
            self.assertTrue(all(sum(vertices[a-1][0] * vertices[b-1][1] -
                                    vertices[b-1][0] * vertices[a-1][1]
                                    for a, b in zip(f, f[1:] + f[:1])) > 0 for f in faces))
            edges = oriented_edges(faces)
            self.assertEqual(sum(len(e) == 1 for e in edges.values()), 8)
            self.assertTrue(all(len(e) == 1 or sorted(e) == [False, True] for e in edges.values()))

    def test_cube_shared_edges_valence_three(self):
        out = self.build(FIX / "cube.obj")
        vertices, faces = obj(out / "mesh.obj")
        self.assertEqual((len(vertices), len(faces)), (26, 24))
        self.assertTrue(all(len(f) == 4 for f in faces))
        edges = oriented_edges(faces)
        self.assertEqual(len(edges), 48)
        self.assertTrue(all(sorted(e) == [False, True] for e in edges.values()))
        for axis in vertices[0]:
            self.assertAlmostEqual(axis, -5 / 9)
        self.assertIn((0, -0.75, -0.75), vertices)

    def test_pentagon_query_affine_reconstruction_replay(self):
        source = FIX / "pentagon.obj"
        control, source_faces = obj(source)
        out = self.build(source, levels=3)
        vertices, faces = obj(out / "mesh.obj")
        self.assertEqual(len(faces), 80)
        self.assertTrue(all(len(f) == 4 for f in faces))
        stencil = json.loads((out / "stencils.json").read_text())
        for point, row in zip(vertices, stencil["weights"], strict=True):
            self.assertAlmostEqual(sum(w for i, w in row), 1.0)
            for axis in range(3):
                self.assertAlmostEqual(point[axis], sum(control[i-1][axis] * w for i, w in row))
        row = json.loads(self.cli("query", out / "stencils.json", 6).stdout)
        self.assertEqual(row["weights"], stencil["weights"][5])
        warped = self.tmp / "moved.obj"
        moved = [(2*x + 5, 2*y - 7, 2*z + 1) for x, y, z in control]
        warped.write_text("".join("v %r %r %r\n" % p for p in moved) +
                          "".join("f " + " ".join(map(str, f)) + "\n" for f in source_faces))
        replay = self.tmp / "replayed.obj"
        self.cli("replay", out / "stencils.json", warped, "--out", replay)
        actual, topology = obj(replay)
        rebuilt = self.build(warped, levels=3, name="rebuilt")
        self.assertEqual(obj(rebuilt / "mesh.obj"), (actual, topology))
        self.assertEqual(topology, faces)
        for (x,y,z), p in zip(vertices, actual):
            self.assertLess(math.dist((2*x+5, 2*y-7, 2*z+1), p), 1e-12)
        graphic = ET.parse(out / "preview.svg")
        self.assertEqual(len(graphic.findall(".//{*}polygon")), 1 + 80)

    def test_oblique_squares_retain_projected_area(self):
        # Place a unit square edge-on to the solid-mesh camera. Also test a
        # nearly edge-on sheet with a slight warp, written as ordinary OBJ.
        u = (0.8, -0.6, 0.0)
        v = (0.6*math.sqrt(1-0.45**2), 0.8*math.sqrt(1-0.45**2), 0.45)
        for name, warp in [("exact", 0), ("near", 1e-7)]:
            src = self.tmp / (name + ".obj")
            src.write_text("".join("v %r %r %r\n" % point for point in [
                (0,0,0), u, (u[0]+v[0], u[1]+v[1], u[2]+v[2]+warp), v]) + "f 1 2 3 4\n")
            plate = ET.parse(self.build(src, name=name) / "preview.svg")
            area = []
            for polygon in plate.findall(".//{*}polygon"):
                xy = [tuple(map(float,p.split(","))) for p in polygon.attrib["points"].split()]
                area.append(abs(sum(x*q-y*p for (x,y),(p,q) in zip(xy,xy[1:]+xy[:1])))/2)
            self.assertEqual(len(area), 5)
            self.assertGreater(area[0], 20000)
            self.assertGreater(min(area[1:]), 2500)
            self.assertAlmostEqual(sum(area[1:])/area[0], 0.75, places=4)

    def test_only_single_face_boundary_corners_are_pinned(self):
        strip = self.tmp / "strip.obj"
        strip.write_text("v 0 0 0\nv 1 -1 0\nv 2 0 0\nv 2 1 0\nv 1 1 0\nv 0 1 0\nf 1 2 5 6\nf 2 3 4 5\n")
        out = self.build(strip, boundary="corners")
        pts, _ = obj(out / "mesh.obj")
        self.assertEqual(pts[0], (0, 0, 0))
        self.assertEqual(pts[1], (1, -0.75, 0))

    def test_individual_control_edit(self):
        out = self.build(FIX / "cube.obj", levels=2)
        edited = self.tmp / "raised.obj"
        edited.write_text((FIX / "cube.obj").read_text().replace("v -1 -1 -1", "v -1 -1 2", 1))
        target = self.tmp / "lifted.obj"
        self.cli("replay", out / "stencils.json", edited, "--out", target)
        new_points, new_faces = obj(target)
        original, faces = obj(out / "mesh.obj")
        weights = json.loads((out / "stencils.json").read_text())["weights"]
        self.assertEqual(faces, new_faces)
        for p, q, row in zip(original, new_points, weights, strict=True):
            self.assertEqual(p[:2], q[:2])
            self.assertAlmostEqual(q[2] - p[2], 3 * dict(row).get(1, 0))
        self.assertEqual(obj(self.build(edited, levels=2, name="fresh") / "mesh.obj"), (new_points, new_faces))

    def test_winding_and_relative_references(self):
        source = self.tmp / "invalid.obj"
        for body, message in [("v 0 0 0\nv 1 0 0\nv 1 1 0\nf 1 2 3\nf 1 2 3\n", "winding"),
                              ("v 0 0 0\nf -1 -2 -3\n", "undefined vertex")]:
            source.write_text(body)
            out = self.tmp / "missing"
            error = self.cli("build", source, "--out", out, success=False)
            self.assertIn(message, error.stderr)
            self.assertFalse(out.exists())

    def creased(self, *paths, levels=1, sharp=1, out="creased"):
        target = self.tmp / out
        args = []
        for path in paths:
            args.extend(("--crease", path))
        self.cli("build", FIX / "cube.obj", "--levels", levels, "--sharp-levels", sharp,
                 "--out", target, *args)
        return target

    def test_sharp_loop_and_decay(self):
        chain = "5,6,7,8,5"
        out = self.creased(chain)
        pts, _ = obj(out / "mesh.obj")
        self.assertEqual(pts[4], (-0.75, -0.75, 1))
        self.assertIn((0, -1, 1), pts)
        table = json.loads((out / "stencils.json").read_text())
        self.assertEqual(dict(table["weights"][4]), {5: 0.75, 6: 0.125, 8: 0.125})
        self.assertEqual(table["crease_edges"], [[5,6],[5,8],[6,7],[7,8]])
        self.assertEqual(table["sharp_levels"], 1)
        expired = self.creased(chain, levels=2, sharp=1, out="expired")
        held = self.creased(chain, levels=2, sharp=2, out="held")
        self.assertLess(obj(expired / "mesh.obj")[0][4][2], 1)
        self.assertEqual(obj(held / "mesh.obj")[0][4], (-0.6875, -0.6875, 1))
        rebuilt = self.tmp / "reopened.obj"
        self.cli("replay", held / "stencils.json", FIX / "cube.obj", "--out", rebuilt)
        self.assertEqual(obj(rebuilt), obj(held / "mesh.obj"))

    def test_crease_dart_junction_and_invalid_selection(self):
        dart = self.creased("1,2")
        smooth = self.build(FIX / "cube.obj")
        self.assertEqual(obj(dart / "mesh.obj")[0][:2], obj(smooth / "mesh.obj")[0][:2])
        junction = self.creased("2,1,4", "1,5", out="junction")
        self.assertEqual(obj(junction / "mesh.obj")[0][0], (-1,-1,-1))
        for source, chain in [("cube", "1,7"), ("cube", "5,6,5"),
                              ("square", "1,2"), ("cube", "9,1"), ("cube", "4")]:
            out = self.tmp / "invalid"
            err = self.cli("build", FIX/(source+".obj"), "--crease", chain, "--out", out, success=False)
            self.assertIn("crease", err.stderr)
            self.assertFalse(out.exists())

    def test_failures_leave_no_partial_bundle(self):
        out = self.tmp / "absent"
        err = self.cli("build", FIX / "touching-fans.obj", "--out", out, success=False)
        self.assertIn("vertex 1", err.stderr)
        self.assertFalse(out.exists())
        good = self.build(FIX / "cube.obj")
        for args in [("query", good / "stencils.json", 0),
                     ("replay", good / "stencils.json", FIX / "square.obj", "--out", out),
                     ("build", FIX / "cube.obj", "--out", good),
                     ("build", FIX / "cube.obj", "--levels", -1, "--out", out)]:
            self.cli(*args, success=False)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
