"""Run three Iris discovery modes and verify each against the row-pair oracle."""
from pathlib import Path

from hyfd import exhaustive, hybrid, load_csv, pair_reference


def main():
    rows = load_csv(Path(__file__).resolve().parent / 'data' / 'iris.csv')
    expected, _ = pair_reference(rows)
    results = (
        ('Hybrid', hybrid(rows)),
        ('Exhaustive', exhaustive(rows)),
        ('No sampling', hybrid(rows, sample=False)),
    )
    print(f'Iris | {len(rows)} rows | {len(rows[0])} columns')
    for name, (dependencies, work) in results:
        if dependencies != expected:
            raise SystemExit(f'FAIL: {name} differs from row-pair oracle')
        print(f'{name:12} {len(dependencies)} minimal FDs | {work["candidate_checks"]:2} candidate checks')
    print('\nVerified FDs (1-based columns):')
    for lhs, rhs in sorted(expected):
        columns = ', '.join(str(column + 1) for column in lhs)
        print(f'  {{{columns}}} -> {rhs + 1}')
    print('\nPASS: every FD agrees with the row-pair oracle.')


if __name__ == '__main__':
    main()
