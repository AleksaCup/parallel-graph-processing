from python.graph import generate_random_graph
from python.sequential.bfs_seq import bfs
from python.parallel.bfs_par import bfs_parallel

from python.benchmark.utils import measure_time, save_results

import os

RESULTS_FILE = "python/data/results/python_bfs_strong.csv"


def main():
    os.makedirs("python/data/results", exist_ok=True)

    graph = generate_random_graph(
        num_nodes=20_000,
        num_edges=60_000,
        seed=42
    )

    #seq bfs
    seq_times = measure_time(lambda: bfs(graph, 0))
    save_results(
        RESULTS_FILE,
        language="python",
        algorithm="bfs",
        version="sequential",
        cores=1,
        times=seq_times
    )

    #par bfs
    for cores in [2, 4, 8]:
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
