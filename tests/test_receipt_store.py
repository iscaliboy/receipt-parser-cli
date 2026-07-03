'''Tests for SQLite persistence and CSV export.'''

import csv
import tempfile
import unittest
from pathlib import Path

from receipt_parser import Receipt
from receipt_store import ReceiptStore


def sample_receipts() -> list[Receipt]:
    return [
        Receipt(tx_hash='0xbb', gas_used=20, log_count=2, status=1, block_number=11),
        Receipt(tx_hash='0xaa', gas_used=10, log_count=0, status=0, block_number=12),
        Receipt(tx_hash='0xcc', gas_used=30, log_count=1, status=1, block_number=None),
    ]


class StoreTests(unittest.TestCase):
    def test_rows_order_by_gas(self) -> None:
        with ReceiptStore() as store:
            store.insert_many(sample_receipts())
            rows = store.rows()
        self.assertEqual([row['tx_hash'] for row in rows], ['0xcc', '0xbb', '0xaa'])

    def test_failed_only(self) -> None:
        with ReceiptStore() as store:
            store.insert_many(sample_receipts())
            rows = store.rows(failed_only=True)
        self.assertEqual([row['tx_hash'] for row in rows], ['0xaa'])

    def test_summary(self) -> None:
        with ReceiptStore() as store:
            store.insert_many(sample_receipts())
            totals = store.summary()
        self.assertEqual(totals, {'total': 3, 'failed': 1, 'gas_used': 60, 'logs': 3})

    def test_replace_duplicate(self) -> None:
        with ReceiptStore() as store:
            store.insert_many(sample_receipts())
            store.insert_many([Receipt(tx_hash='0xaa', gas_used=99, log_count=4, status=1, block_number=12)])
            rows = store.rows()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]['gas_used'], 99)

    def test_export_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.csv'
            with ReceiptStore() as store:
                store.insert_many(sample_receipts())
                written = store.export_csv(path, failed_only=True)
            with path.open(encoding='utf-8', newline='') as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(written, 1)
        self.assertEqual(rows[0]['tx_hash'], '0xaa')


if __name__ == '__main__':
    unittest.main()
