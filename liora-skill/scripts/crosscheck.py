"""Compare located observations. This does not authenticate the underlying records."""
from datetime import date
from decimal import Decimal
import json
import re
import sys

UNITS = {'kg': ('mass',1000), 'g': ('mass',1), 's': ('time',1000),
         'ms': ('time',1), 'min': ('time',60000), 'm': ('length',1000),
         'cm': ('length',10), 'mm': ('length',1), 'km': ('length',1000000),
         'count': ('count',1)}
MONTHS = 'january february march april may june july august september october november december'.split()


def canonical(value):
    raw = str(value).strip().lower()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', raw):
        return 'date', date.fromisoformat(raw).isoformat()
    named = re.fullmatch(r'([a-z]+) (\d{1,2}),? (\d{4})', raw)
    if named:
        month, day, year = named.groups()
        return 'date', date(int(year), MONTHS.index(month)+1, int(day)).isoformat()
    number = re.fullmatch(r'([+-]?\d+(?:\.\d+)?)\s*([a-z]+)?',raw)
    if not number:
        raise ValueError('Use a full date or a supported quantity')
    digits, unit = number.groups()
    if unit is None:
        unit = 'count'
    if unit not in UNITS or len(digits)>20:
        raise ValueError('Unsupported unit or precision')
    kind, scale = UNITS[unit]
    value = Decimal(digits)*scale
    if kind == 'count' and value != int(value):
        raise ValueError('Counts must be integers')
    return kind, format(value.normalize(),'f')


def compare(spec):
    required = set(spec['required'])
    if not required or not all(isinstance(x,str) and x.strip() for x in required):
        raise ValueError('Name the required sources')
    observed = {}
    invalid = []
    for row in spec['observations']:
        source = row.get('source')
        if source not in required:
            raise ValueError('Unexpected source')
        if not str(row.get('value','')).strip() or not row.get('locator','').strip():
            continue
        try:
            value = canonical(row['value'])
        except ValueError:
            invalid.append(source)
            continue
        observed.setdefault(source,[]).append(value)
    values = {v for entries in observed.values() for v in entries}
    missing = sorted(required-set(observed))
    if invalid or len({v[0] for v in values})>1:
        status = 'incomparable'
    elif len(values)>1:
        status = 'conflict'
    elif missing:
        status = 'missing'
    elif len(required)<2:
        status = 'single source'
    else:
        status = 'agreement'
    return dict(status=status,normalized=observed,missing=missing,invalid=invalid,
                review='Check source independence, authority and meaning separately.')


if __name__ == '__main__':
    print(json.dumps(compare(json.load(sys.stdin)),indent=2))
