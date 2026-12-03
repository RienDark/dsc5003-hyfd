"""Exact minimal FD discovery for header-free categorical CSVs.

Core reimplementation inspired by Papenbrock & Naumann (SIGMOD 2016).
"""
import argparse
import csv
import json
from itertools import combinations
from pathlib import Path


def width_of(rows):
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError('Expected a nonempty rectangular relation')
    return len(rows[0])


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def decode(cover):
    return {(tuple(bits(mask)), rhs) for rhs, masks in enumerate(cover) for mask in masks}


def exhaustive(rows):
    """Enumerate left sides by size, test via distinct projections."""
    width = width_of(rows)
    cover = [set() for _ in range(width)]
    tests = 0
    for size in range(width):
        for lhs in combinations(range(width), size):
            mask = sum(1 << col for col in lhs)
            eligible = [rhs for rhs in range(width) if not mask & (1 << rhs)
                        and not any(old & mask == old for old in cover[rhs])]
            if not eligible:
                continue
            keys = [tuple(row[i] for i in lhs) for row in rows]
            groups = len(set(keys))
            for rhs in eligible:
                tests += 1
                if len({(key, row[rhs]) for key, row in zip(keys, rows)}) == groups:
                    cover[rhs].add(mask)
    return decode(cover), {'candidate_checks': tests}


def pair_reference(rows):
    """Independent oracle for small inputs: check the pairwise FD definition."""
    width = width_of(rows)
    violations = [set() for _ in range(width)]
    for left, right in combinations(rows, 2):
        agreement = frozenset(i for i in range(width) if left[i] == right[i])
        for rhs in set(range(width)) - agreement:
            violations[rhs].add(agreement)
    output = set()
    for rhs in range(width):
        minimal = []
        possible = [i for i in range(width) if i != rhs]
        for size in range(width):
            for lhs in combinations(possible, size):
                key = frozenset(lhs)
                if not any(old <= key for old in minimal) and not any(key <= x for x in violations[rhs]):
                    minimal.append(key)
                    output.add((lhs, rhs))
    return output, {}


def hybrid(rows, *, sample=True):
    """Maintain minimal candidates compatible with all observed counterexamples."""
    width = width_of(rows)
    all_columns = (1 << width) - 1
    cover = [{0} for _ in range(width)]
    observed = set()
    validated = set()
    stats = dict(sample_pairs=0, sampled_patterns=0, validation_patterns=0,
                 candidate_checks=0, rounds=0)
    # Position list indexes omit singleton clusters. Rows keep original values.
    plis = []
    for col in range(width):
        buckets = {}
        for index, row in enumerate(rows):
            buckets.setdefault(row[col], []).append(index)
        plis.append([cluster for cluster in buckets.values() if len(cluster) > 1])

    def incorporate(i, j):
        agree = sum(1 << k for k, (a, b) in enumerate(zip(rows[i], rows[j])) if a == b)
        if agree in observed or agree == all_columns:
            return False
        observed.add(agree)
        disagree = all_columns ^ agree
        for rhs in bits(disagree):
            masks = cover[rhs]
            invalid = {mask for mask in masks if mask & agree == mask}
            if not invalid:
                continue
            masks.difference_update(invalid)
            extensions = disagree ^ (1 << rhs)
            for mask in sorted(invalid):
                for col in bits(extensions):
                    new = mask | (1 << col)
                    if not any(old & new == old for old in masks):
                        supersets = {old for old in masks if old & new == new}
                        masks.difference_update(supersets)
                        masks.add(new)
        return True

    def witness(mask, rhs):
        lhs = tuple(bits(mask))
        if not lhs:
            return next(((0, j) for j in range(1, len(rows)) if rows[0][rhs] != rows[j][rhs]), None)
        pivot = lhs[0]
        if len(lhs) == 1:
            for cluster in plis[pivot]:
                first = cluster[0]
                for j in cluster[1:]:
                    if rows[first][rhs] != rows[j][rhs]:
                        return first, j
            return None
        rest = lhs[1:]
        for cluster in plis[pivot]:
            seen = {}
            for j in cluster:
                row = rows[j]
                key = tuple(row[k] for k in rest)
                first = seen.setdefault(key, j)
                if rows[first][rhs] != row[rhs]:
                    return first, j
        return None

    if sample:
        for col, clusters in enumerate(plis):
            neighbors = ((col - 1) % width, (col + 1) % width)
            for cluster in clusters:
                cluster.sort(key=lambda i: tuple(rows[i][k] for k in neighbors))

    # A bounded schedule interleaves focused sampling and size-ordered exact checks.
    distances = iter((1, 2, 4) if sample else ())
    while True:
        stats['rounds'] += 1
        distance = next(distances, None)
        if distance is not None:
            for clusters in plis:
                for cluster in clusters:
                    for i in range(len(cluster) - distance):
                        stats['sample_pairs'] += 1
                        stats['sampled_patterns'] += incorporate(cluster[i], cluster[i + distance])
        pending = sorted(((mask, rhs) for rhs, masks in enumerate(cover) for mask in masks
                          if (mask, rhs) not in validated),
                         key=lambda fd: (fd[0].bit_count(), fd[0], fd[1]))
        if not pending:
            return decode(cover), stats
        # On the final pass, keep validating until the candidate cover is settled.
        for mask, rhs in pending:
            if mask not in cover[rhs]:
                continue
            stats['candidate_checks'] += 1
            pair = witness(mask, rhs)
            if pair is None:
                validated.add((mask, rhs))
            else:
                fresh = incorporate(*pair)
                assert fresh, 'Current candidate already contradicted by observed evidence'
                stats['validation_patterns'] += 1


def load_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        return [tuple(row) for row in csv.reader(source, strict=True)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, help='header-free UTF-8 CSV')
    parser.add_argument('--algorithm', choices=('hybrid', 'exhaustive', 'no-sample'), default='hybrid')
    parser.add_argument('--limit', type=int, help='use a prefix of this many rows')
    parser.add_argument('--output', type=Path, help='save full FD set as JSON')
    options = parser.parse_args()
    if options.limit is not None and options.limit < 1:
        parser.error('--limit must be positive')
    rows = load_csv(options.csv)[:options.limit]
    if options.algorithm == 'exhaustive':
        fds, work = exhaustive(rows)
    else:
        fds, work = hybrid(rows, sample=options.algorithm == 'hybrid')
    # Use 1-based column numbers in interchange files and on screen.
    ordered = sorted(fds, key=lambda p: (len(p[0]), p[0], p[1]))
    result = {'rows': len(rows), 'columns': len(rows[0]), 'fd_count': len(fds),
              'work': work, 'fds': [{'lhs': [c + 1 for c in lhs], 'rhs': rhs + 1} for lhs, rhs in ordered]}
    if options.output:
        options.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f'{options.algorithm}: {len(rows):,} rows, {len(rows[0])} columns, {len(fds):,} minimal FDs')
    print(json.dumps(work))
    for lhs, rhs in ordered[:6]:
        print(f'  {tuple(c+1 for c in lhs)} -> {rhs+1}')


if __name__ == '__main__':
    main()
