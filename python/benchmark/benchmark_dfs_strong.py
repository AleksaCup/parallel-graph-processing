from python.graph import generate_random_graph
from python.sequential.dfs_seq import dfs
from python.parallel.dfs_par import dfs_parallel

from python.benchmark.utils import measure_time, save_results

import os

RESULTS_FILE = "python/data/results/python_dfs_strong.csv"


def main():
    os.makedirs("python/data/results", exist_ok=True)

    graph = generate_random_graph(
        num_nodes=20_000,
        num_edges=60_000,
        seed=42
    )

    start_nodes = list(range(0, 50))

    #seq dfs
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
