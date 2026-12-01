import unittest

import topology


def analyze(polygons):
    return topology.analyze(dict(enumerate(polygons, start=1)))


class TopologyTests(unittest.TestCase):
    def test_single_quad_retains_four_sides(self):
        result = analyze([[1, 2, 3, 4]])
        self.assertEqual(result['edge_count'], 4)
        self.assertEqual(result['boundary_chains'], [
            {'vertices': [1, 2, 3, 4, 1], 'closed': True}])

    def test_closed_tetrahedron(self):
        result = analyze([[1, 3, 2], [1, 2, 4], [2, 3, 4], [3, 1, 4]])
        self.assertEqual(result['edge_count'], 6)
        self.assertEqual(result['problem_edges'], [])
        self.assertEqual(result['singular_vertices'], [])

    def test_same_direction_retains_the_two_original_uses(self):
        result = analyze([[1, 2, 3], [1, 2, 4]])
        self.assertEqual(result['problem_edges'][0],
                         {'vertices': [1, 2], 'kind': 'same_direction',
                          'uses': [[1, 1, 2], [2, 1, 2]]})

    def test_book_spine_has_three_faces_and_three_boundary_paths(self):
        result = analyze([[1, 2, 3], [2, 1, 4], [1, 2, 5]])
        self.assertEqual(result['problem_edges'][0]['kind'], 'nonmanifold')
        self.assertEqual(result['problem_edges'][0]['uses'],
                         [[1, 1, 2], [2, 2, 1], [3, 1, 2]])
        self.assertEqual([c['vertices'] for c in result['boundary_chains']],
                         [[1, 3, 2], [1, 4, 2], [1, 5, 2]])

    def test_shells_touching_only_at_vertex(self):
        faces = [[1, 3, 2], [1, 2, 4], [2, 3, 4], [3, 1, 4]]
        result = analyze(faces + [[1, 6, 5], [1, 5, 7], [5, 6, 7], [6, 1, 7]])
        self.assertEqual(result['problem_edges'], [])
        self.assertEqual(result['singular_vertices'][0]['vertex'], 1)
        self.assertEqual(result['singular_vertices'][0]['fans'], [[1, 2, 4], [5, 6, 8]])

    def test_reverse_and_rotated_duplicates_preserve_original_ids(self):
        result = analyze([[7, 3, 4, 2], [4, 3, 7, 2], [3, 4, 2, 7]])
        self.assertEqual(result['duplicate_faces'], [[1, 2, 3]])
