from python.graph import generate_random_graph
from python.sequential.dfs_seq import dfs
from python.parallel.dfs_par import dfs_parallel

from python.benchmark.utils import measure_time, save_results

import os

RESULTS_FILE = "python/data/results/python_dfs_weak.csv"

BASE_NODES = 10_000
BASE_EDGES = 30_000
BASE_STARTS = 25


def main():
    os.makedirs("python/data/results", exist_ok=True)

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
                lambda: [dfs(graph, s) for s in start_nodes]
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
