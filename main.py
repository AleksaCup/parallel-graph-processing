"""Run Python benchmark suites from one entrypoint.

Usage:
  python3 main.py                 # runs all 4 benchmark suites
  python3 main.py --list          # list available suites
  python3 main.py --only bfs_strong dfs_weak
"""

from __future__ import annotations

import argparse
import importlib
import sys
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkTask:
    key: str
    module_path: str
    description: str


TASKS: tuple[BenchmarkTask, ...] = (
    BenchmarkTask(
        key="bfs_strong",
        module_path="python.benchmark.benchmark_bfs_strong",
        description="Python BFS strong scaling",
    ),
    BenchmarkTask(
        key="dfs_strong",
        module_path="python.benchmark.benchmark_dfs_strong",
        description="Python DFS strong scaling",
    ),
    BenchmarkTask(
        key="bfs_weak",
        module_path="python.benchmark.benchmark_bfs_weak",
        description="Python BFS weak scaling",
    ),
    BenchmarkTask(
        key="dfs_weak",
        module_path="python.benchmark.benchmark_dfs_weak",
        description="Python DFS weak scaling",
    ),
)

TASKS_BY_KEY = {task.key: task for task in TASKS}


def run_task(task: BenchmarkTask) -> None:
    print(f"\n[START] {task.key} -> {task.description}")
    started = time.perf_counter()

    module = importlib.import_module(task.module_path)
    if not hasattr(module, "main"):
        raise RuntimeError(f"Module {task.module_path} does not expose main()")

    module.main()

    elapsed = time.perf_counter() - started
    print(f"[DONE ] {task.key} ({elapsed:.2f}s)")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Single entrypoint for all Python benchmark suites"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available benchmark suite keys and exit",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        metavar="SUITE",
        choices=sorted(TASKS_BY_KEY.keys()),
        help="Run only selected suite keys",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    if args.list:
        print("Available suites:")
        for task in TASKS:
            print(f"  - {task.key}: {task.description}")
        return 0

    selected = TASKS if not args.only else tuple(TASKS_BY_KEY[key] for key in args.only)

    for task in selected:
        run_task(task)

    print("\nAll requested benchmark suites finished successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
