import unittest
import reading
import emulsion as e
from datetime import date
import numpy as np

class Artwork(unittest.TestCase):
    def test_marker_coordinates(self):
        for path in reading.PLATES:
            recipe=reading.recipe(path)
            width,height=recipe['width'],round(.64*recipe['width'])
            landmarks=reading.markers(recipe)
            self.assertEqual(len({row['date'] for row in landmarks}),3)
            for row in landmarks:
                t=np.array([row['mean_solar_min']])
                az,alt=e.sun(date.fromisoformat(row['date']),t,recipe['lat'],recipe['lon'])
                x,y,ok=e.project(az,alt,recipe['facing'],recipe['fov'],width,height,recipe['top'])
                self.assertTrue(ok[0])
                self.assertAlmostEqual(x[0],row['pixel_x'])
                self.assertAlmostEqual(y[0],row['pixel_y'])
                self.assertGreater(row['transmission'], .2)
