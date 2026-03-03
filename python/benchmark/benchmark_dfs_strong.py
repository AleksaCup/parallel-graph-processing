from pathlib import Path

from python.graph import generate_random_graph
from python.sequential.dfs_seq import dfs
from python.parallel.dfs_par import dfs_parallel

from python.benchmark.utils import measure_time, reset_results_file, save_results

import os

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_FILE = REPO_ROOT / "python/data/results/python_dfs_strong.csv"


def dfs_multi_start_seq(graph, start_nodes):
    visited = set()
    for s in start_nodes:
        if s not in visited:
            visited.update(dfs(graph, s))
    return visited


def main():
    os.makedirs(REPO_ROOT / "python/data/results", exist_ok=True)
    reset_results_file(RESULTS_FILE)

    graph = generate_random_graph(
        num_nodes=100_000,
        num_edges=300_000,
        seed=42
    )

    start_nodes = list(range(0, 120))

    #seq dfs
    seq_times = measure_time(
        lambda: dfs_multi_start_seq(graph, start_nodes)
    )

    save_results(
        RESULTS_FILE,
        language="python",
        algorithm="dfs",
        version="sequential",
        cores=1,
        times=seq_times
    )

    #par dfs
    for cores in [2, 4, 8]:
        par_times = measure_time(
            lambda: dfs_parallel(graph, start_nodes, num_workers=cores)
        )

        save_results(
            RESULTS_FILE,
            language="python",
            algorithm="dfs",
            version="parallel",
            cores=cores,
            times=par_times
        )


if __name__ == "__main__":
    main()
