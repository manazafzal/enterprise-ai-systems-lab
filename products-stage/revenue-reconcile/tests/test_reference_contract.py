"""Fail closed prior to allocation when a line reference is not canonical."""

import json
import unittest
from cases import basic
from reconcile import analyze


def changed(field, value, index=0):
    documents = basic()
    rows = json.loads(documents[index]['text'])
    rows[0][field] = value
    documents[index]['text'] = json.dumps(rows)
    return documents


class ReferenceContract(unittest.TestCase):
    def hold(self, field, value, reason, index=0):
        result = analyze(changed(field, value, index))
        self.assertEqual(result['status'], 'HOLD')
        self.assertEqual(result['reason'], reason)
        self.assertEqual(result['external_effects'], 0)

    def test_positive_exact_json_and_csv_line_references(self):
        for fmt in ('json', 'csv'):
            self.assertEqual(analyze(basic(fmt=fmt))['status'], 'PROPOSE_REVIEW')

    def test_document_id_delimiter_rejected(self):
        self.hold('doc', 'PO/001', 'INVALID_LINE_ID')

    def test_line_id_delimiter_rejected(self):
        self.hold('line', 'L1/2', 'INVALID_LINE_ID')

    def test_noncanonical_whitespace_or_control_id_rejected(self):
        for token in (' PO-001', 'PO-001 ', 'PO\n001'):
            with self.subTest(token=token):
                self.hold('doc', token, 'INVALID_LINE_ID')

    def test_delimited_reference_must_be_exactly_two_nonempty_tokens(self):
        for ref in ('PO-001', 'PO-001/', '/L1', 'PO-001/L1/extra', 'PO-001/ L1'):
            with self.subTest(ref=ref):
                self.hold('refs', [ref], 'INVALID_REFERENCE', index=1)

    def test_csv_invalid_document_id_rejected_before_matching(self):
        inputs = basic(fmt='csv')
        inputs[0]['text'] = inputs[0]['text'].replace('PO-001', 'PO/001')
        result = analyze(inputs)
        self.assertEqual((result['status'], result['reason']), ('HOLD', 'INVALID_LINE_ID'))
