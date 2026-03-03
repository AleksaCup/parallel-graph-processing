import csv
import os
import time
from statistics import mean, stdev
from typing import Callable, List


HEADER = [
    "language",
    "algorithm",
    "version",
    "cores",
    "run",
    "time",
    "avg_time",
    "std_dev",
    "is_outlier",
    "outlier_count",
]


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


def _median(sorted_values: List[float]) -> float:
    n = len(sorted_values)
    mid = n // 2
    if n % 2 == 0:
        return (sorted_values[mid - 1] + sorted_values[mid]) / 2
    return sorted_values[mid]


def _iqr_outlier_flags(values: List[float]) -> List[bool]:
    if len(values) < 4:
        return [False] * len(values)

    sorted_values = sorted(values)
    n = len(sorted_values)
    lower_half = sorted_values[: n // 2]
    upper_half = sorted_values[(n + 1) // 2 :]

    q1 = _median(lower_half)
    q3 = _median(upper_half)
    iqr = q3 - q1

    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    return [v < low or v > high for v in values]


def reset_results_file(filename: str | os.PathLike[str]) -> None:
    os.makedirs(os.path.dirname(str(filename)) or ".", exist_ok=True)
    with open(filename, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)


def save_results(
    filename: str | os.PathLike[str],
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
    outlier_flags = _iqr_outlier_flags(times)
    outlier_count = sum(outlier_flags)

    os.makedirs(os.path.dirname(str(filename)) or ".", exist_ok=True)

    with open(filename, mode="a", newline="") as f:
        writer = csv.writer(f)

        for run_idx, (t, is_outlier) in enumerate(zip(times, outlier_flags), start=1):
            writer.writerow(
                [
                    language,
                    algorithm,
                    version,
                    cores,
                    run_idx,
                    t,
                    0.0,
                    0.0,
                    int(is_outlier),
                    0,
                ]
            )

        writer.writerow(
            [
                language,
                algorithm,
                version,
                cores,
                "summary",
                0.0,
                avg,
                std,
                0,
                outlier_count,
            ]
        )
