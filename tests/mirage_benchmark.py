"""From the repository root run PYTHONPATH=auto python tests/mirage_benchmark.py."""
import json
from pathlib import Path
from analyze import run

if __name__ == '__main__':
    for q, key in [(12, 'fsCkn4IcjmE'), (25, 'kd17Vc5VWeI'), (47, 'OMIWogOCcVQ')]:
        try:
            result = run(key, '9995', review={})
            assert not result['reviewed']
            events = result['events']
            print(q, len(events), sum(e[7] or 0 for e in events), result['coverage'])
        except ValueError as exc:
            result = dict(key=key, error=str(exc))
            print(q, exc)
        Path(f'.cache/auto{q}.json').write_text(json.dumps(result))
