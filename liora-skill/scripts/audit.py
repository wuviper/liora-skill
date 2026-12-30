"""Compare a reply with explicit constraints and located observations."""
import json
import re
import sys
from pathlib import Path
if __package__:
    from . import media
else:
    import media

MONTHS = 'January February March April May June July August September October November December'.split()
MONTH = '|'.join(m for month in MONTHS for m in (month, month[:3]))
DATE = re.compile(r'\b(?:('+MONTH+r')\.?\s+(\d{1,2})|(\d{1,2})\s+('+MONTH+r'))(?:st|nd|rd|th)?\b', re.I)


def dates(text):
    return {((a or d)[:3].lower(), int(b or c)) for a,b,c,d in DATE.findall(text)}


def audit(spec):
    text = spec['reply']
    lines = text.strip().splitlines()
    shape = bool(text.strip()) and len(lines) == spec.get('lines', len(lines))
    if 'max_words' in spec:
        shape &= len(text.split()) <= spec['max_words']
    required = spec.get('include', [])
    excluded = spec.get('avoid', [])
    missing = [v for v in required if not re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)', text, re.I)]
    forbidden = [v for v in excluded if v.casefold() in text.casefold()]
    claims = {}
    for field in spec.get('facts', []):
        name, sources = field['name'], field['sources']
        def normalize(v):
            if name != 'date':
                return {v.strip().casefold()} if v.strip() else set()
            return dates(v)
        observations = [normalize(s['value']) for s in sources if s.get('source') and s.get('locator')]
        known = set().union(*observations)
        actual = normalize(text if name == 'date' else field.get('claim',''))
        if name != 'date' and not any(re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',text.casefold()) for v in actual):
            actual = set()
        if len(known)>1:
            status = 'conflicting sources'
        elif not known or len(observations)!=len(sources) or not all(observations):
            status = 'insufficient evidence'
        elif not actual:
            status = 'missing claim'
        elif actual != known:
            status = 'mismatch'
        else:
            status = 'matches observations'
        if name in claims:
            raise ValueError('Combine observations for the same fact')
        if status == 'matches observations' and re.search(r'\b(?:not|never|incorrect|false|cancelled|canceled|unconfirmed)\b', text, re.I):
            status = 'review context'
        claims[name] = status
    artifacts = {}
    for item in spec.get('files', []):
        path = Path(item['path'])
        result = media.inspect_file(path)
        valid = not result['errors'] and not result['warnings'] and result['format'] == item['format']
        artifacts[str(path)] = 'structure checked' if valid else 'missing or invalid'
    return dict(factual_verification='manual review required', format=bool(shape), requirements=dict(missing=missing, forbidden=forbidden),
                evidence=claims or 'insufficient evidence', delivery=artifacts or 'no files checked',
                review='Check meaning, source authority and final rendering manually.')


if __name__ == '__main__':
    print(json.dumps(audit(json.load(sys.stdin)),indent=2))
