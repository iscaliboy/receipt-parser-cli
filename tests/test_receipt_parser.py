'''Tests for receipt parsing and aggregation.'''

import json
import tempfile
import unittest
from pathlib import Path

from receipt_parser import filter_failed, load_receipts, parse_quantity, parse_receipt, summarize


class QuantityTests(unittest.TestCase):
    def test_hex_and_decimal(self) -> None:
        self.assertEqual(parse_quantity('0x10'), 16)
        self.assertEqual(parse_quantity('42'), 42)
        self.assertEqual(parse_quantity(7), 7)

    def test_zero_and_empty(self) -> None:
        self.assertEqual(parse_quantity('0x0'), 0)
        with self.assertRaises(ValueError):
            parse_quantity('')

    def test_rejects_negative(self) -> None:
        with self.assertRaises(ValueError):
            parse_quantity(-1)

    def test_rejects_bool(self) -> None:
        with self.assertRaises(ValueError):
            parse_quantity(True)


class ReceiptTests(unittest.TestCase):
    def test_normalizes_fields(self) -> None:
        receipt = parse_receipt({
            'transactionHash': '0xabc',
            'blockNumber': '0x2a',
            'gasUsed': '0x5208',
            'status': '0x0',
            'logs': [{'index': 0}, {'index': 1}],
        })
        self.assertEqual(receipt.tx_hash, '0xabc')
        self.assertEqual(receipt.block_number, 42)
        self.assertEqual(receipt.gas_used, 21000)
        self.assertEqual(receipt.log_count, 2)
        self.assertTrue(receipt.failed)

    def test_missing_status_defaults_to_success(self) -> None:
        receipt = parse_receipt({'transactionHash': '0xdef', 'gasUsed': 1})
        self.assertFalse(receipt.failed)
        self.assertEqual(receipt.log_count, 0)

    def test_missing_hash_raises(self) -> None:
        with self.assertRaisesRegex(ValueError, 'missing a transaction hash'):
            parse_receipt({'gasUsed': 1})


class LoadTests(unittest.TestCase):
    def test_loads_rpc_result_envelope(self) -> None:
        payload = {'result': [{'transactionHash': '0xaa', 'gasUsed': '0x10', 'logs': [{'a': 1}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            receipts = load_receipts(path)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].gas_used, 16)

    def test_reports_bad_item_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps([{'gasUsed': '0x1'}]), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'receipt 0: receipt is missing'):
                load_receipts(path)

    def test_filter_and_summarize(self) -> None:
        receipts = [
            parse_receipt({'transactionHash': '0x1', 'gasUsed': 10, 'status': 0}),
            parse_receipt({'transactionHash': '0x2', 'gasUsed': 20, 'status': 1, 'logs': [1, 2]}),
        ]
        self.assertEqual([item.tx_hash for item in filter_failed(receipts)], ['0x1'])
        self.assertEqual(summarize(receipts), {'total': 2, 'failed': 1, 'gas_used': 30, 'logs': 2})


if __name__ == '__main__':
    unittest.main()
