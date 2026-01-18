import csv
import time
import os
from statistics import mean, stdev
from typing import Callable, List


HEADER = ["language", "algorithm", "version", "cores", "time", "avg_time", "std_dev"]


def measure_time(func: Callable, runs: int = 30) -> List[float]:
    """
    Returns list of execution times.
    """
    times = []

    for _ in range(runs):
        start = time.perf_counter()
        func()
        end = time.perf_counter()
        times.append(end - start)

    return times


def save_results(
    filename: str,
    language: str,
    algorithm: str,
    version: str,
    cores: int,
    times: List[float],
):
    """
    Saving benchmark results to a CSV file.
    """
    avg = mean(times)
    std = stdev(times) if len(times) > 1 else 0.0

    file_exists = os.path.exists(filename)
    file_empty = (not file_exists) or (os.path.getsize(filename) == 0)

    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)

    with open(filename, mode="a", newline="") as f:
        writer = csv.writer(f)

        if file_empty:
            writer.writerow(HEADER)

        for t in times:
            writer.writerow([language, algorithm, version, cores, t, avg, std])
