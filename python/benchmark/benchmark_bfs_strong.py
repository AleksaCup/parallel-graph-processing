from pathlib import Path

from python.graph import generate_random_graph
from python.sequential.bfs_seq import bfs
from python.parallel.bfs_par import bfs_parallel

from python.benchmark.utils import measure_time, reset_results_file, save_results

import os

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_FILE = REPO_ROOT / "python/data/results/python_bfs_strong.csv"


def main():
    os.makedirs(REPO_ROOT / "python/data/results", exist_ok=True)
    reset_results_file(RESULTS_FILE)

    graph = generate_random_graph(
        num_nodes=100_000,
        num_edges=300_000,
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
