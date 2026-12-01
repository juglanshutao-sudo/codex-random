import csv
import io
import itertools
import unittest

from lattice import Context


class ErrorLocations(unittest.TestCase):
    def test_unterminated_multiline_field(self):
        with self.assertRaisesRegex(ValueError, 'line 3'):
            Context.read(io.StringIO('object,A\n"broken\ncontinued'))
