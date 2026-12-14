"""Reproducible measurement of bundled examples, not a scalability benchmark."""
import json
from pathlib import Path
from bluffcheck.engine import analyze

root=Path(__file__).resolve().parents[1]
for example in ['weak','strong']:
    report=analyze(root/'examples'/example)
    print(json.dumps({k:report[k] for k in ('project','score','coverage','counts','duration','generated')}))
