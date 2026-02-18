from python.graph import generate_random_graph
from python.sequential.bfs_seq import bfs
from python.parallel.bfs_par import bfs_parallel

from python.benchmark.utils import measure_time, save_results

import os

RESULTS_FILE = "python/data/results/python_bfs_weak.csv"

BASE_NODES = 10_000
BASE_EDGES = 30_000


def main():
    os.makedirs("python/data/results", exist_ok=True)

    for cores in [1, 2, 4, 8]:
        num_nodes = BASE_NODES * cores
        num_edges = BASE_EDGES * cores

        graph = generate_random_graph(
            num_nodes=num_nodes,
            num_edges=num_edges,
            seed=42
        )

        # seq bfs (1 core)
        if cores == 1:
            seq_times = measure_time(lambda: bfs(graph, 0))
            save_results(
                RESULTS_FILE,
                language="python",
                algorithm="bfs",
                version="sequential",
                cores=1,
                times=seq_times
            )

        # par bfs
        par_times = measure_time(
            lambda: bfs_parallel(graph, 0, num_workers=cores)
        )

        save_results(
            RESULTS_FILE,
            language="python",
            algorithm="bfs",
            version="parallel",
            cores=cores,
            times=par_times
        )


if __name__ == "__main__":
    main()
