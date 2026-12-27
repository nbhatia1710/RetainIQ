from pathlib import Path
import hashlib
import json
import os
import subprocess
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
ACTIONS = ['control', 'discount', 'support', 'downgrade', 'onboarding']


def config(path=None):
    path = path or os.getenv('RETAINIQ_CONFIG', str(ROOT / 'config/default.yaml'))
    with open(path) as f:
        c = yaml.safe_load(f)
    c['database_url'] = os.getenv('DATABASE_URL', c['database_url'])
    c['output'] = str((ROOT / c['output']).resolve())
    Path(c['output']).mkdir(parents=True, exist_ok=True)
    return c


def path(c, name):
    return Path(c['output']) / name


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (pd.Timestamp, Path)):
        return str(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def save_json(c, name, value):
    path(c, name).write_text(json.dumps(clean(value), indent=2, allow_nan=False))


def read_json(c, name):
    return json.loads(path(c, name).read_text())


def ratio(a, b):
    return float(a / b) if b else None


def metadata(c):
    digest = hashlib.sha256()
    for file in sorted(path(c, 'raw').glob('*.csv')):
        digest.update(file.name.encode())
        digest.update(file.read_bytes())
    ch = hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()
    version = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    return {'run_id': f'{digest.hexdigest()[:10]}-{ch[:8]}', 'dataset_hash': digest.hexdigest(),
            'config_hash': ch, 'code_version': version or 'uncommitted workspace',
            'synthetic': True, 'seed': c['seed'], 'config': c}
