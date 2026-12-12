"""Run before building Data. Requires duckdb==1.4.3."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'scripts/database_playground.html'
CHECK = ROOT / 'data/evidence/check_duckdb.py'
REPORT = CHECK.with_name('duckdb.json')


def fingerprints():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (LAB, CHECK)}


def summary():
    try:
        report = json.loads(REPORT.read_text())
        if (report['sha256'] == fingerprints() and report['version'] == '1.4.3'
                and [r['actual'] for r in report['results']] == [[2,140],[2,140],[3,260]]):
            day = report['utc'][:10]
            return f'DuckDB 1.4.3 · Snapshot query tested separately on {day} UTC'
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return 'Snapshot query verification pending for this revision'


if __name__ == '__main__':
    report = json.loads(subprocess.check_output([sys.executable, str(CHECK)]))
    if report['version'] != '1.4.3':
        raise ValueError('Install duckdb==1.4.3 to reproduce the pinned run')
    report['sha256'] = fingerprints()
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    print(summary())

ENGINE_CHECK = CHECK.with_name('check_engines.py')
ENGINE_REPORT = CHECK.with_name('engines.json')


def engine_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (LAB, ENGINE_CHECK)}


def engine_labels():
    try:
        report = json.loads(ENGINE_REPORT.read_text())
        results = report['results']
        if (report['sha256'] == engine_hashes() and len(results) == 4
                and all(r['actual'] == r['expected'] and r.get('image', r.get('distribution','')).startswith(name + '@')
                        for r, name in zip(results, ['postgres','mongo','redis','neo4j']))):
            return [f"{r['version']} · {report['utc'][:10]} UTC" for r in results]
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return []


def save_engines(report):
    report['sha256'] = engine_hashes()
    ENGINE_REPORT.write_text(json.dumps(report, indent=2) + '\n')
    if not engine_labels():
        raise ValueError('Engine results did not match')


if __name__ == '__main__' and '--engines' in sys.argv:
    save_engines(json.loads(subprocess.check_output([sys.executable, str(ENGINE_CHECK)])))
    print(engine_labels())
