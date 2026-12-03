"""Reproduce the four Table 1 datasets and a fixed-width row-prefix sweep."""
import argparse
import csv
import hashlib
import json
import os
import platform
import statistics
from pathlib import Path
from time import perf_counter

from hyfd import exhaustive, hybrid, load_csv

ROOT = Path(__file__).resolve().parent
PAPER = {'iris': (150, 5, 4, .1), 'balance-scale': (625, 5, 1, .1),
         'abalone': (4177, 9, 137, .2), 'nursery': (12960, 9, 1, .5)}
METHODS = {'hybrid': hybrid, 'exhaustive': exhaustive,
           'no_sample': lambda rows: hybrid(rows, sample=False)}


def measure(rows, repeats):
    reference = None
    samples = {name: [] for name in METHODS}
    work = {}
    for rep in range(repeats):
        order = list(METHODS)
        for name in order[rep % len(order):] + order[:rep % len(order)]:
            start = perf_counter()
            fds, counters = METHODS[name](rows)
            samples[name].append(perf_counter() - start)
            if reference is None:
                reference = fds
            assert fds == reference, f'{name} differs from reference: {fds ^ reference}'
            assert work.setdefault(name, counters) == counters
    serialized = [{'lhs': [i+1 for i in lhs], 'rhs': rhs+1} for lhs, rhs in sorted(reference)]
    return {'rows': len(rows), 'columns': len(rows[0]), 'fd_count': len(reference), 'exact_match': True,
            'fds': serialized, 'methods': {name: {'samples_s': values, 'median_s': statistics.median(values),
                                                   **work[name]} for name, values in samples.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--out', type=Path, default=ROOT/'results')
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive')
    args.out.mkdir(exist_ok=True, parents=True)
    report = {'repeats': args.repeats, 'python': platform.python_version(), 'system': platform.platform(),
              'cpu': os.getenv('PROCESSOR_IDENTIFIER') or platform.processor(), 'datasets': {}, 'row_sweep': []}
    for name, published in PAPER.items():
        path = ROOT/'data'/f'{name}.csv'
        rows = load_csv(path)
        result = measure(rows, args.repeats)
        assert tuple(result[k] for k in ('rows', 'columns', 'fd_count')) == published[:3], name
        result.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), paper_count=published[2], paper_hyfd_s=published[3])
        report['datasets'][name] = result
        print(name, result['fd_count'], {k: round(v['median_s'], 5) for k, v in result['methods'].items()}, flush=True)
    nursery = load_csv(ROOT/'data'/'nursery.csv')
    for size in (500, 2000, 5000):
        report['row_sweep'].append(measure(nursery[:size], args.repeats))
    report['row_sweep'].append({k: v for k, v in report['datasets']['nursery'].items() if k != 'sha256'})
    (args.out/'benchmark.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    with (args.out/'comparison.csv').open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f)
        out.writerow(['dataset','rows','columns','local_fd_count','paper_fd_count','local_hybrid_ms','local_exhaustive_ms','local_no_sample_ms','paper_hyfd_s','input_sha256'])
        for name, r in report['datasets'].items():
            out.writerow([name,r['rows'],r['columns'],r['fd_count'],r['paper_count'],
                          *[f'{r["methods"][k]["median_s"]*1000:.3f}' for k in METHODS],r['paper_hyfd_s'],r['sha256']])


if __name__ == '__main__':
    main()
