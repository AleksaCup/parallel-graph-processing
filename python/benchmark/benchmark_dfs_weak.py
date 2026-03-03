from pathlib import Path

from python.graph import generate_random_graph
from python.sequential.dfs_seq import dfs
from python.parallel.dfs_par import dfs_parallel

from python.benchmark.utils import measure_time, reset_results_file, save_results

import os

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_FILE = REPO_ROOT / "python/data/results/python_dfs_weak.csv"

BASE_NODES = 25_000
BASE_EDGES = 75_000
BASE_STARTS = 40


def dfs_multi_start_seq(graph, start_nodes):
    visited = set()
    for s in start_nodes:
        if s not in visited:
            visited.update(dfs(graph, s))
    return visited


def main():
    os.makedirs(REPO_ROOT / "python/data/results", exist_ok=True)
    reset_results_file(RESULTS_FILE)

    for cores in [1, 2, 4, 8]:
        num_nodes = BASE_NODES * cores
        num_edges = BASE_EDGES * cores
        start_nodes = list(range(0, BASE_STARTS * cores))

        graph = generate_random_graph(
            num_nodes=num_nodes,
            num_edges=num_edges,
            seed=42
        )

        # seq dfs (1 core)
        if cores == 1:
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

        # par dfs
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
