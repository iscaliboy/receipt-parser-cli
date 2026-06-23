'''Command line entry point for receipt parsing and export.'''

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from receipt_parser import load_receipts
from receipt_store import ReceiptStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Parse transaction receipt JSON exports and report gas and log counts.',
    )
    parser.add_argument('receipts', type=Path, help='JSON file containing receipts')
    parser.add_argument('--failed-only', action='store_true', help='show only receipts with status 0')
    parser.add_argument('--db', type=Path, help='SQLite file for persistent storage')
    parser.add_argument('--csv', type=Path, help='write the filtered rows to CSV')
    return parser


def format_row(row: dict[str, object]) -> str:
    block = row['block_number'] if row['block_number'] is not None else '-'
    status = 'failed' if row['status'] == 0 else 'ok'
    values = [str(row['tx_hash']), str(block), status, str(row['gas_used']), str(row['log_count'])]
    return '\t'.join(values)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.receipts)
    except (OSError, ValueError) as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2

    store = ReceiptStore(args.db if args.db is not None else ':memory:')
    try:
        store.insert_many(receipts)
        rows = store.rows(failed_only=args.failed_only)
        if args.csv is not None:
            written = store.export_csv(args.csv, failed_only=args.failed_only)
            print(f'wrote {written} rows to {args.csv}', file=sys.stderr)
        print('tx_hash\tblock\tstatus\tgas_used\tlogs')
        for row in rows:
            print(format_row(row))
        totals = store.summary()
        summary = 'total={0} failed={1} gas_used={2} logs={3}'.format(
            totals['total'], totals['failed'], totals['gas_used'], totals['logs']
        )
        print(summary, file=sys.stderr)
    finally:
        store.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
