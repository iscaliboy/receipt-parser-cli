'''Utilities for normalizing transaction receipt JSON exports.'''

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class Receipt:
    tx_hash: str
    gas_used: int
    log_count: int
    status: int
    block_number: int | None = None

    @property
    def failed(self) -> bool:
        return self.status == 0


def parse_quantity(value: Any) -> int:
    '''Normalize a JSON quantity into a non-negative integer.'''
    if isinstance(value, bool):
        raise ValueError('boolean is not a quantity')
    if isinstance(value, int):
        if value < 0:
            raise ValueError('quantity must be non-negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError('quantity is empty')
        try:
            number = int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ValueError(f'invalid quantity: {value!r}') from exc
        if number < 0:
            raise ValueError('quantity must be non-negative')
        return number
    raise ValueError(f'unsupported quantity type: {type(value).__name__}')


def _pick(payload: dict[str, Any], *names: str, default: Any = None) -> Any:
    for name in names:
        if name in payload:
            return payload[name]
    return default


def parse_receipt(payload: dict[str, Any]) -> Receipt:
    '''Convert one receipt object into a normalized record.'''
    if not isinstance(payload, dict):
        raise ValueError('receipt must be an object')
    tx_hash = str(_pick(payload, 'transactionHash', 'transaction_hash', 'hash', 'tx_hash', default='')).strip()
    if not tx_hash:
        raise ValueError('receipt is missing a transaction hash')
    gas_used = parse_quantity(_pick(payload, 'gasUsed', 'gas_used', 'gas', default=0))
    logs = _pick(payload, 'logs', default=[])
    if logs is None:
        logs = []
    log_count = len(logs) if isinstance(logs, list) else parse_quantity(logs)
    status = parse_quantity(_pick(payload, 'status', default=1))
    if status not in (0, 1):
        raise ValueError(f'unexpected status: {status}')
    block_value = _pick(payload, 'blockNumber', 'block_number')
    block_number = None if block_value is None else parse_quantity(block_value)
    return Receipt(
        tx_hash=tx_hash,
        gas_used=gas_used,
        log_count=log_count,
        status=status,
        block_number=block_number,
    )


def load_receipts(path: str | Path) -> list[Receipt]:
    '''Load receipts from an array, a receipts wrapper, or an RPC result.'''
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if isinstance(raw, dict):
        if 'receipts' in raw:
            raw = raw['receipts']
        elif isinstance(raw.get('result'), list):
            raw = raw['result']
        else:
            raw = [raw]
    if not isinstance(raw, list):
        raise ValueError('receipt JSON must be an object or an array')
    receipts: list[Receipt] = []
    for index, item in enumerate(raw):
        try:
            receipts.append(parse_receipt(item))
        except ValueError as exc:
            raise ValueError(f'receipt {index}: {exc}') from exc
    return receipts


def filter_failed(receipts: Iterable[Receipt]) -> list[Receipt]:
    '''Return receipts whose normalized status is zero.'''
    return [receipt for receipt in receipts if receipt.failed]


def summarize(receipts: Iterable[Receipt]) -> dict[str, int]:
    '''Aggregate counts and gas across receipts.'''
    items = list(receipts)
    return {
        'total': len(items),
        'failed': sum(1 for item in items if item.failed),
        'gas_used': sum(item.gas_used for item in items),
        'logs': sum(item.log_count for item in items),
    }
