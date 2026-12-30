"""Replay a user-owned JSON event list. No hidden state or file writes."""
import json
import sys
from copy import deepcopy


def replay(events):
    snapshots = [({}, {}, {})]
    for event in events:
        op = event['op']
        values, conflicts, owners = deepcopy(snapshots[-1])
        if op == 'restore':
            index = event['turn']
            if type(index) is not int or not 0 <= index < len(snapshots):
                raise ValueError('Unknown checkpoint')
            values, conflicts, owners = deepcopy(snapshots[index])
        elif op == 'withdraw':
            key = event['key']
            if key not in values:
                raise ValueError('Cannot withdraw an unknown constraint')
            values.pop(key)
            conflicts.pop(key, None)
        elif op == 'handoff':
            owners[event['output']] = event['owner']
        elif op in ('set', 'replace', 'resolve'):
            key, value = event['key'], event['value']
            if op == 'set' and key in values and (key in conflicts or values[key] != value):
                alternatives = conflicts.setdefault(key, [values[key]])
                if value not in alternatives:
                    alternatives.append(value)
            else:
                if op == 'resolve' and value not in conflicts.get(key, []):
                    raise ValueError('Choose a recorded alternative')
                if op == 'replace' and key not in values:
                    raise ValueError('Missing prior constraint')
                values[key] = value
                conflicts.pop(key, None)
        else:
            raise ValueError('Unknown event')
        snapshots.append((values, conflicts, owners))
    values, conflicts, owners = snapshots[-1]
    return dict(turn=len(events), active={k:v for k,v in values.items() if k not in conflicts},
                conflicts=conflicts, owners=owners, ready=not conflicts)


if __name__ == '__main__':
    print(json.dumps(replay(json.load(sys.stdin))))
