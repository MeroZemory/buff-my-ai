"""Compare an actual downloaded CSV with the independently fixed order records."""
import csv
import sys
from enum import IntEnum
from pathlib import Path

class Status(IntEnum):
    MATCH = 0
    MISMATCH = 1
    UNVERIFIABLE = 2


EXPECTED = {'r1': ('0042', '1500'), 'r2': ('1203', '2700')}


def compare(path):
    try:
        with Path(path).open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != ['key', 'number', 'amount']:
                return Status.UNVERIFIABLE, 'Cannot verify: expected columns key,number,amount.'
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as error:
        return Status.UNVERIFIABLE, f'Cannot verify: {error}'
    found = {}
    issues = []
    for row in rows:
        key = row.get('key')
        if None in row or any(value is None for value in row.values()):
            return Status.UNVERIFIABLE, 'Cannot verify: malformed row.'
        elif key in found:
            issues.append(f'Duplicate key: {key}')
        else:
            found[key] = (row['number'], row['amount'])
    for key in sorted(EXPECTED.keys() - found.keys()):
        issues.append(f'Missing key: {key}')
    for key in sorted(found.keys() - EXPECTED.keys()):
        issues.append(f'Unexpected key: {key}')
    for key in sorted(EXPECTED.keys() & found.keys()):
        if found[key] != EXPECTED[key]:
            issues.append(f'{key}: expected {EXPECTED[key]}, got {found[key]}')
    return (Status.MISMATCH if issues else Status.MATCH), '; '.join(issues) if issues else 'Matches both records.'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('Usage: python tests/check_orders.py path/to/orders.csv', file=sys.stderr)
        sys.exit(2)
    status, message = compare(sys.argv[1])
    print(message)
    sys.exit(status)
