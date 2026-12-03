# DSC5003 Track 2: HyFD Replication

A single-threaded Python reimplementation of the core algorithm from *A Hybrid Approach to Functional Dependency Discovery* (Papenbrock and Naumann, SIGMOD 2016). A functional dependency (FD) `X → A` says that rows agreeing on all columns in `X` also agree on column `A`. This implementation discovers the minimal non-trivial FDs of a header-free CSV.

## Setup and quick start

Requires **Python 3.10+**. All runtime and test code uses the standard library; there is nothing to install with pip. Run these commands from the repository root. On systems where the interpreter is named `python3`, use `python3` in place of `python`.

```sh
git clone https://github.com/RienDark/dsc5003-hyfd.git
cd dsc5003-hyfd
python -m unittest -v
python demo_iris.py
python hyfd.py data/iris.csv --output iris-hybrid.json
```

The Iris demo checks every FD from the three local methods against an independent row-pair reference. It should finish with `PASS: every FD agrees with the row-pair oracle.` The CLI also accepts `--algorithm exhaustive` and `--algorithm no-sample`. Fields are compared as literal strings, including empty strings; output columns are numbered from 1. An empty left-hand list means the target column is constant.

## Repository structure

| Path | Purpose |
| --- | --- |
| `hyfd.py` | Hybrid discovery, exhaustive projection baseline, row-pair correctness reference, and CSV CLI |
| `test_hyfd.py` | Unit tests for edge cases and seeded random relations |
| `demo_iris.py` | Short, independent correctness check on Iris |
| `benchmark.py` | Benchmark driver covering four datasets and a Nursery row-prefix sweep |
| `data/` | Exact header-free benchmark CSV inputs used for this replication |
| [`results/benchmark.json`](results/benchmark.json) | Five-run results, environment, SHA-256 input digests, complete minimal FD sets, and method counters |
| [`results/comparison.csv`](results/comparison.csv) | Compact dataset and timing comparison |

## Reproduce the evaluation

```sh
python benchmark.py --repeats 1 --out quick-rerun
python benchmark.py --repeats 5 --out rerun
```

Use the first command for a one-pass check; the second takes several minutes. Both create `benchmark.json` and `comparison.csv` in the selected directory. The benchmark compares the complete FD sets from the hybrid, exhaustive, and no-sampling implementations and checks dataset dimensions and FD counts against the paper's Table 1. Across machines, compare the input digests and `(lhs, rhs)` results; execution times are machine-specific.

| Dataset | Rows | Columns | Minimal FDs (local and paper Table 1) |
| --- | ---: | ---: | ---: |
| Iris | 150 | 5 | 4 |
| Balance Scale | 625 | 5 | 1 |
| Abalone | 4,177 | 9 | 137 |
| Nursery | 12,960 | 9 | 1 |

## Scope and sources

The implementation reproduces focused row-pair sampling, candidate specialization, and exact validation. It uses fixed sampling offsets and Python data structures in place of the original adaptive sampling schedule and Java implementation details. The original Java implementation was not run; agreement with the paper refers to Table 1's FD counts, while complete set equality is verified among the local implementations.

- Thorsten Papenbrock and Felix Naumann. 2016. *A Hybrid Approach to Functional Dependency Discovery*. SIGMOD, pp. 821–833. [DOI](https://doi.org/10.1145/2882903.2915203) · [HPI paper PDF](https://hpi.de/fileadmin/user_upload/fachgebiete/naumann/publications/PDFs/2016_papenbrock_a.pdf)
- Benchmark inputs: [HPI Repeatability — FDs and ODs](https://hpi.de/en/database-group/projects/data-integration-projects/repeatability/data-profiling/fds/). The repository preserves the HPI CSVs as distributed. Their parsed rows match the corresponding UCI data files. UCI lists each dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): [Iris, R. A. Fisher](https://doi.org/10.24432/C56C76), [Balance Scale, R. Siegler](https://doi.org/10.24432/C5488X), [Abalone, Warwick Nash, Tracy Sellers, Simon Talbot, Andrew Cawthorn, and Wes Ford](https://doi.org/10.24432/C55C7W), and [Nursery, Vladislav Rajkovic](https://doi.org/10.24432/C5P88W).
- [Original HyFD implementation](https://github.com/HPI-Information-Systems/metanome-algorithms/tree/master/HyFD) (reference, not bundled).
