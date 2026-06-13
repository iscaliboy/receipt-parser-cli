'''SQLite persistence and CSV export for parsed receipts.'''

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Iterable

from receipt_parser import Receipt


SCHEMA = '''
CREATE TABLE IF NOT EXISTS receipts (
    tx_hash TEXT PRIMARY KEY,
    block_number INTEGER,
    status INTEGER NOT NULL,
    gas_used INTEGER NOT NULL,
    log_count INTEGER NOT NULL
)
'''


class ReceiptStore:
    def __init__(self, path: str | Path = ':memory:') -> None:
        self._connection = sqlite3.connect(str(path))
        self._connection.row_factory = sqlite3.Row
        self._connection.execute(SCHEMA)
        self._connection.commit()

    def __enter__(self) -> ReceiptStore:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        self._connection.close()

    def insert_many(self, receipts: Iterable[Receipt]) -> int:
        rows = [
            (receipt.tx_hash, receipt.block_number, receipt.status, receipt.gas_used, receipt.log_count)
            for receipt in receipts
        ]
        with self._connection:
            self._connection.executemany(
                'INSERT OR REPLACE INTO receipts '
                '(tx_hash, block_number, status, gas_used, log_count) '
                'VALUES (?, ?, ?, ?, ?)',
                rows,
            )
        return len(rows)

    def rows(self, failed_only: bool = False) -> list[dict[str, object]]:
        query = 'SELECT tx_hash, block_number, status, gas_used, log_count FROM receipts'
        if failed_only:
            query += ' WHERE status = 0'
        query += ' ORDER BY gas_used DESC, tx_hash ASC'
        return [dict(row) for row in self._connection.execute(query)]

    def summary(self) -> dict[str, int]:
        row = self._connection.execute(
            'SELECT COUNT(*) AS total, '
            'COALESCE(SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END), 0) AS failed, '
            'COALESCE(SUM(gas_used), 0) AS gas_used, '
            'COALESCE(SUM(log_count), 0) AS logs '
            'FROM receipts'
        ).fetchone()
        return {
            'total': int(row['total']),
            'failed': int(row['failed']),
            'gas_used': int(row['gas_used']),
            'logs': int(row['logs']),
        }

    def export_csv(self, path: str | Path, failed_only: bool = False) -> int:
        rows = self.rows(failed_only=failed_only)
        fieldnames = ['tx_hash', 'block_number', 'status', 'gas_used', 'log_count']
        with Path(path).open('w', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return len(rows)
