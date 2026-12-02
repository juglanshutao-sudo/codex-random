import unittest
from identity import Episode, compare


def item(guid, url, title='Test'):
    return Episode(title, (guid,) if guid else (), (url,) if url else ())


class IdentityTests(unittest.TestCase):
    def test_feed_swap(self):
        old = [item('g1','a'), item('g2','b')]
        new = [item('g2','a'), item('g1','b')]
        result = compare(old, new)['groups']
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['status'], 'review')
        self.assertEqual(len(result[0]['evidence']), 4)

    def test_same_side_collision(self):
        groups = compare([item('g','a'),item('g','b')], [])['groups']
        self.assertEqual(groups[0]['status'], 'review')

    def test_cases(self):
        old = [item('g','u'),item('g1','u1'),item('g2','u2'),item('g3','u3'),item('g4','u4'),item('','')]
        new = [item('g4','u4','Changed'),item('other','u2'),item('g1','moved'),item('g','u'),item('new','u5')]
        result = compare(old,new)
        self.assertEqual([g['status'] for g in result['groups']], [
            'unchanged','media-url-changed','guid-changed','old-only','metadata-changed','review','new-only'])
        refs = [ref for g in result['groups'] for ref in g['items']]
        self.assertCountEqual(refs, result['episodes'])

    def test_namespace_and_case(self):
        self.assertEqual(len(compare([item('Foo','X')],[item('X','foo')])['groups']), 2)


if __name__ == '__main__':
    unittest.main()
