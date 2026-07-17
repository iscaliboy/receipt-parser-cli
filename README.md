# receipt-parser-cli

`receipt-parser-cli` reads Ethereum-style transaction receipt JSON exports, normalizes hex quantities, and reports gas usage and log counts. It can keep a local SQLite index and export the filtered view as CSV for downstream analysis.

## Context

Receipt dumps arrive as a bare array, a `{"receipts": [...]}` wrapper, or an RPC `{"result": [...]}` envelope. The parser accepts all three so the same command works on archive extracts and ad-hoc exports.

## Behavior

- `status` accepts `0x0`/`0x1`, decimal `0`/`1`, and missing status defaults to success.
- `gasUsed` is parsed from hex or decimal strings and integers.
- `logs` may be a list; the stored value is its length.
- Duplicate transaction hashes are replaced by the newest insert.
- `--failed-only` filters on normalized status before printing or exporting.
- `--db` keeps results in SQLite; without it the run uses an in-memory database.
- `--csv` writes the same filtered rows that are printed.
- Exit code 2 indicates unreadable or malformed JSON input; successful runs return 0 even when no rows match.

## Usage

```sh
python cli.py receipts.json --failed-only --db receipts.db --csv failed.csv
```

Output is tab-separated with a header. A summary line goes to stderr so stdout can be piped.

## Known limits

- Only the fields needed for gas and log summaries are validated.
- Log payloads are counted, not decoded.
- SQLite uses `INSERT OR REPLACE`; historical versions of a transaction are not retained.
- The CSV writer emits the printed columns only.

## Tests

```sh
python -m unittest discover -s tests -v
```
