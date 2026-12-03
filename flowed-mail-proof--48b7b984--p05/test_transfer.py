import quopri
import unittest
from email import policy
from email.parser import BytesParser

from flowed import ProofError, proof
from test_flowed import mail, meaning


class Transfer(unittest.TestCase):
    def test_padding_and_marker_are_distinct(self):
        data = b'A =\t \r\n=20\r\nB\t \r\nC'
        with self.subTest('comment and padded transport continuation'):
            report = proof(mail(data, encoding='(start) quoted-printable (end)'), None, 24)[2]
            self.assertEqual(meaning(report), [('paragraph', 0, 'A B'), ('fixed', 0, 'C')])
        with self.assertRaises(ProofError):
            proof(mail('QQ==', encoding='base64 other'), None, 24)

    def test_storage_channel_cannot_erase_flow_marker(self):
        source = mail('> Turn the page  \r\n> please\r\n> -- \r\n')
        _, saved, report = proof(source, None, 16)
        node = BytesParser(policy=policy.default).parsebytes(saved)
        self.assertEqual(node['Content-Transfer-Encoding'].cte, 'quoted-printable')
        transfer = node.get_payload().encode('ascii')
        self.assertFalse(any(line.endswith((b' ', b'\t')) for line in transfer.splitlines()))
        self.assertEqual(node.get_payload(decode=True), quopri.decodestring(transfer))
        self.assertIn(b'-- \r\n', node.get_payload(decode=True))
        padded = b'\r\n'.join(line + b' \t' for line in transfer.splitlines()) + b'\r\n'
        archived = saved.split(b'\r\n\r\n', 1)[0] + b'\r\n\r\n' + padded
        self.assertEqual(meaning(report), meaning(proof(archived, None, 16)[2]))
